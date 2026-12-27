pyCME 0.1.0 · Windows x64 CPU

Getting started

Read COMPONENTS.txt and NOTICE.txt for the third-party terms. Verify the
ZIP against its .zip.sha256 file, then extract the entire archive into a
new folder. Keep _internal next to pyCME.exe. No system Python is needed.
This is an unsigned portable build. Keep Windows security checks enabled.

Run pyCME.exe. Settings → Language switches between English and Simplified
Chinese. Press F5 to run the seven-mode check. Look for 80 steps and 81
samples. Under Examples, choose the fixed-power sweep. Press F5 again.
It takes 32,000 steps and produces 641 samples. Drag the time slider to
compare the spectrum, fast-time waveform and circulating power.
A region above half maximum alone cannot establish a stable soliton.

Shift+F5 requests cancellation. Completed samples remain available.
Use File to save the project as JSON, export the whole run as HDF5 or
export a spectrum at the displayed sample to CSV. Choose new names outside
the application directory. If you have changed the inputs, run again for
matching outputs. You can close the application and remove the extracted
folder without deleting results saved elsewhere.

Parameters and scans

Ctrl+N creates a device project or an independent normalized project.
The first holds incident power fixed during a sweep. The second holds X
fixed. Switching from Device to Normalized copies the inputs once.
Edit and save the two models separately. Returning to Device leaves
its inputs unchanged. Enter power in mW, detuning in MHz and phase
as a fraction of a turn. Enter D₂ to D₅ or import dispersion JSON.

Keep up to ten projects and examples open. All tabs share one queue.
F5 submits and locks inputs. Press Ctrl+Shift+D to edit a copy or
Shift+F5 to withdraw a queued job or request cancellation.

Open Two-dimensional scan under Simulation. Replace an existing
scan only with Replace scan inputs from this tab. For a continuous
sweep, select one or several points on the map and continue at fixed
detuning. Save the dynamic scan and the held result separately. The
default storage retains a field and statistics at each point.

Textbooks and examples

Press F1 for the offline textbook. Open E01–E05 from Examples, then
press F1 or select Offline guide in the bottom-right corner for the
matching chapter. Press / to search.
The text, equations, fonts, data and exercises are self-contained.
With no default browser, open _internal\examples\guide\en\index.html or
_internal\examples\guide\zh\index.html manually. Only external references
require a connection. Help → Check for updates contacts GitHub on request.
It never downloads or installs an update automatically.

Try the two-seed E03 teaching run first. The research setting runs 1,000
trajectories and can take many hours on a CPU. For E04, review the
evidence independently before revealing the proposed label. Default
literature batches keep seeds.json with the protocol and environment.
Export results before closing. Reopening that file prepares a replay.
It does not resume an interrupted run. Keep the original program and
runtime details. Use a separate batch to compare different environments.

Optional checks

Open PowerShell in the extracted pyCME folder. Use a fresh output path
in a writable parent directory for each command.

$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\First check"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-panel "..\Scan check"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-examples "..\Case check"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

The examples check saves each preset as HDF5, reopens it and checks
E03 and E04 teaching batches. Exit 0 indicates a completed check.
For exit 1 inspect error in report.json. For exit 2 check the arguments,
permissions and output path. Scientific interpretation and convergence
are covered separately in the textbook. BUILD.json and binaries.json
identify the application revision, environment and native libraries.
