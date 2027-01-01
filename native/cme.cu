// One independent, symmetric modal window per block. No device-side allocation.
// The host supplies the exact SI steps, output indices and sweep coefficients.
#include <cuda_runtime.h>

using C = double2;

__device__ inline C operator+(C a, C b) { return {a.x+b.x, a.y+b.y}; }
__device__ inline C operator-(C a, C b) { return {a.x-b.x, a.y-b.y}; }
__device__ inline C operator*(double a, C b) { return {a*b.x, a*b.y}; }
__device__ inline C operator*(C a, C b) { return {a.x*b.x-a.y*b.y, a.x*b.y+a.y*b.x}; }
__device__ inline C conjugate(C a) { return {a.x, -a.y}; }
__device__ inline C times_i(C a) { return {-a.y, a.x}; }
__device__ inline double power(C a) { return a.x*a.x+a.y*a.y; }

// The odd-radix butterflies share the sums and differences of opposite inputs.
template<int M, int R, bool Inverse>
__device__ __forceinline__ void butterfly(C (&z)[R], const C *roots) {
    if constexpr (R == 2) {
        C sum = z[0] + z[1];
        z[1] = z[0] - z[1];
        z[0] = sum;
    } else {
        static_assert(R % 2 == 1);
        constexpr int pairs = R/2;
        C sum[pairs], diff[pairs];
        C dc = z[0];
        #pragma unroll
        for (int k = 1; k <= pairs; ++k) {
            sum[k-1] = z[k] + z[R-k];
            diff[k-1] = z[k] - z[R-k];
            dc = dc + sum[k-1];
        }
        #pragma unroll
        for (int h = 1; h <= pairs; ++h) {
            C real = z[0], imag = {};
            #pragma unroll
            for (int k = 1; k <= pairs; ++k) {
                C w = roots[(k*h % R)*(M/R)];
                real = real + w.x * sum[k-1];
                imag = imag + w.y * diff[k-1];
            }
            C odd = times_i(imag);
            z[h] = Inverse ? real + odd : real - odd;
            z[R-h] = Inverse ? real - odd : real + odd;
        }
        z[0] = dc;
    }
}

// Positive sign DIF yields digit-reversed angles. The pointwise cubic
// commutes with this permutation, so negative sign DIT consumes it in place.
template<int M, int Span, int R, bool Inverse>
__device__ __forceinline__ void layer(C *a, const C *roots) {
    constexpr int stride = Span/R;
    static_assert(Span % R == 0);
    for (int e = threadIdx.x; e < M/R; e += blockDim.x) {
        const int j = e % stride;
        const int base = e/stride * Span + j;
        C z[R];
        #pragma unroll
        for (int k = 0; k < R; ++k) {
            z[k] = a[base + k*stride];
            if (!Inverse && k && stride > 1)
                z[k] = z[k] * conjugate(roots[k*j*(M/Span)]);
        }
        butterfly<M, R, Inverse>(z, roots);
        #pragma unroll
        for (int k = 0; k < R; ++k) {
            if (Inverse && k && stride > 1)
                z[k] = z[k] * roots[k*j*(M/Span)];
            a[base + k*stride] = z[k];
        }
    }
    __syncthreads();
}

template<int M, int Span, bool Inverse, int R, int... Rest>
__device__ __forceinline__ void transform(C *a, const C *roots) {
    if constexpr (Inverse) layer<M, Span, R, true>(a, roots);
    if constexpr (sizeof...(Rest) > 0)
        transform<M, Span/R, Inverse, Rest...>(a, roots);
    else
        static_assert(Span == R);
    if constexpr (!Inverse) layer<M, Span, R, false>(a, roots);
}

enum Operation { Evolve, Field, Kerr, Rhs };

struct Buffers {
    C *state;
    const C *linear;
    const C *drive;
    const double *g0;
    const C *roots;
    const double *schedule;
    C *history;
    int *failed;
};

template<int N, int M, int T, int... Radices>
__device__ __forceinline__ void integrate(Buffers buf, int first, int last, int frames,
                                          int width, int split, Operation op) {
    constexpr int center = N/2;
    static_assert(N % 2 && M >= 2*N-1 && T > center);
    __shared__ C a[M], pump;
    const int tid = threadIdx.x;
    const int task = blockIdx.x;
    const int offset = task*N;
    const int j[2] = {tid, N-1-tid};
    const int bin[2] = {tid-center+M, center-tid};
    const bool active[2] = {tid <= center, tid < center};
    C state[2] = {}, linear[2] = {};
    #pragma unroll
    for (int s = 0; s < 2; ++s) {
        if (active[s]) {
            state[s] = buf.state[offset+j[s]];
            linear[s] = buf.linear[offset+j[s]];
        }
    }
    const double g = buf.g0[task];
    for (int step = first; step < last; ++step) {
        const double *row = buf.schedule + step*width;
        const double h = row[0];
        C base[2] = {state[0], state[1]}, sum[2] = {};
        #pragma unroll 1
        for (int stage = 0; stage < 4; ++stage) {
            // One thread owns both reflected modes throughout all four stages.
            if (tid < center) {
                a[bin[0]] = state[0];
                a[bin[1]] = state[1];
            }
            if (tid == center) {
                pump = state[0];
                a[0] = split && op != Field ? C{} : state[0];
            }
            for (int i = center+1+tid; i < M-center; i += T) a[i] = {};
            __syncthreads();
            C p = pump;
            transform<M, M, true, Radices...>(a, buf.roots);
            if (op == Field) {
                for (int i = tid; i < M; i += T) buf.history[task*M+i] = a[i];
                return;
            }
            for (int i = tid; i < M; i += T) {
                C u = a[i];
                a[i] = split ? power(u)*(u + 2.*p) + conjugate(p)*(u*u)
                             : power(u)*u;
            }
            __syncthreads();
            transform<M, M, false, Radices...>(a, buf.roots);
            // The narrow schedule is the one-source, center-mode fast path.
            // A sparse stage carries grid detuning and (slot, shift, Re, Im)
            // for each distinct driven or shifted mode. No dense N x steps table.
            const int stride = (width - 2)/3;
            const double *point = row + 2 + stride*((stage+1)/2);
            const double delta = width == 2 ? 0. : point[0];
            C before[2] = {state[0], state[1]};
            #pragma unroll
            for (int s = 0; s < 2; ++s) {
                if (!active[s]) continue;
                const bool central = tid == center;
                C cubic = (1./M)*a[central ? 0 : bin[s]];
                if (split) {
                    if (central) cubic = cubic + power(p)*p;
                    else {
                        cubic = cubic + (2.*power(p))*before[s];
                        cubic = cubic + (p*p)*conjugate(before[1-s]);
                    }
                }
                C slope = (linear[s] - C{0, delta}) * before[s];
                if (g != 0.) slope = slope + g*times_i(cubic);
                if (width > 11) {
                    for (int k = 1; k < stride; k += 4) {
                        if (j[s] != int(point[k])) continue;
                        slope = slope - point[k+1]*times_i(before[s]);
                        slope = slope + C{point[k+2], point[k+3]};
                        break;
                    }
                } else if (central) {
                    slope = slope + (width == 2 ? buf.drive[task] : C{point[1], point[2]});
                }
                if (op) {
                    buf.history[offset+j[s]] = op == Kerr ? cubic : slope;
                } else if (stage < 3) {
                    sum[s] = stage == 0 ? slope : sum[s] + 2.*slope;
                    state[s] = base[s] + (stage == 2 ? h : .5*h)*slope;
                } else {
                    state[s] = base[s] + (h/6.)*(sum[s]+slope);
                    if (!isfinite(state[s].x) || !isfinite(state[s].y))
                        atomicMin(buf.failed + task, step);
                    int frame = int(row[1]);
                    if (frame) buf.history[(task*frames+frame-1)*N+j[s]] = state[s];
                }
            }
            if (op) return;
            // Nobody can reuse the transform buffer until all modes have read it.
            __syncthreads();
        }
    }
    #pragma unroll
    for (int s = 0; s < 2; ++s)
        if (active[s]) buf.state[offset+j[s]] = state[s];
}

#define WINDOW(N, M, T, ...) \
extern "C" __global__ __launch_bounds__(T) void cme_v3_##N##_##M##_##T( \
    C *state, const C *linear, const C *drive, const double *g0, \
    const C *roots, const double *schedule, C *history, int *failed, \
    int first, int last, int frames, int width, int split, int op) { \
    Buffers buf{state, linear, drive, g0, roots, schedule, history, failed}; \
    integrate<N, M, T, __VA_ARGS__>(buf, first, last, frames, width, split, Operation(op)); \
}

WINDOW(7, 14, 32, 2, 7)
WINDOW(33, 66, 32, 2, 3, 11)
WINDOW(65, 132, 64, 2, 2, 3, 11)
WINDOW(81, 162, 64, 2, 3, 3, 3, 3)
WINDOW(97, 196, 64, 2, 2, 7, 7)
WINDOW(101, 210, 64, 2, 3, 5, 7)
WINDOW(129, 264, 96, 2, 2, 2, 3, 11)
WINDOW(193, 385, 128, 5, 7, 11)
WINDOW(257, 525, 160, 3, 5, 5, 7)
WINDOW(321, 648, 192, 2, 2, 2, 3, 3, 3, 3)
WINDOW(385, 770, 224, 2, 5, 7, 11)
WINDOW(513, 1029, 288, 3, 7, 7, 7)
WINDOW(769, 1540, 416, 2, 2, 5, 7, 11)
WINDOW(1025, 2058, 544, 2, 3, 7, 7, 7)
WINDOW(1281, 2592, 672, 2, 2, 2, 2, 2, 3, 3, 3, 3)
