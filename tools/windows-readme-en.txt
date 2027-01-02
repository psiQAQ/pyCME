pyCME 1.1.0 · Windows x64

Getting started

Read COMPONENTS.txt and NOTICE.txt for the third-party terms. Verify the
ZIP against its .zip.sha256 file, then extract the entire archive into a
new folder. Keep _internal next to pyCME.exe. No system Python is needed.
This is an unsigned portable build. Keep Windows security checks enabled.

Run pyCME.exe. Settings → Language switches between English and Simplified
Chinese. The soliton sweep opens without starting a computation.

{GPU}

Choose the seven-mode check under Examples and press F5. Expect 80 steps and
81 samples. Under Examples, choose the fixed-power sweep. Press F5 again.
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
Set input power or normalized drive X at the pump nodes.
Switching from Device to Normalized copies the inputs once.
Edit and save the two models separately. Returning to Device leaves
its inputs unchanged. Enter power in mW, detuning in MHz and phase
as a fraction of a turn. Enter D₂ to D₅ or import dispersion JSON.

Keep up to ten projects and examples open. All tabs share one queue.
F5 submits and locks inputs. Press Ctrl+Shift+D to edit a copy or
Shift+F5 to withdraw a queued job or request cancellation.

Open the multi-pump example. Set a tooth, initial phase and independent
detuning and power nodes for each laser. In Integration and sampling
choose the RK4 step and output stride. Changing the stride alone preserves
the step count. Continue a hold from a selected frame with its field and
accumulated pump phases.

Textbooks and examples

Press F1 for the offline textbook. Open E01–E12 from Examples, then
press F1 or select Offline guide in the bottom-right corner for the
matching chapter. Press / to search.
The text, equations, fonts, data and exercises are self-contained.
With no default browser, open _internal\examples\guide\en\index.html or
_internal\examples\guide\zh\index.html manually. Only external references
require a connection. Help → Check for updates contacts GitHub on request.
It never downloads or installs an update automatically.

Choose a script in Appendix J. Click Download .py and check its source,
environment and commands. The plots also offer data downloads. To run a
script, use the matching pyCME source and Python environment. The portable
program opens individual projects and never runs the downloaded scripts.
For comparisons keep initial fields, phases, versions and device details.
Peak counts alone do not establish soliton stability.

Optional checks

Open PowerShell in the extracted pyCME folder. Use a fresh output path
in a writable parent directory for each command.

$p = Start-Process .\pyCME.exe -ArgumentList '--self-test "..\First check"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-panel "..\Scan check"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-examples "..\Case check"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

The examples check opens the guides in both languages, runs the presets
and reopens each HDF5 result. Exit 0 indicates a completed check.
For exit 1 inspect error in report.json. For exit 2 check the arguments,
permissions and output path. Scientific interpretation and convergence
are covered separately in the textbook. BUILD.json and binaries.json
identify the application revision, environment and native libraries.

Optional GPU check

Keep the original program ZIP. In PowerShell, open the folder containing
pyCME.exe. Adjust the ZIP path. Choose a new output folder outside the app.

.\test-gpu.ps1 -Device 0 -Archive ..\pyCME-1.1.0-windows-x64.zip -Output "..\GPU 0"

If local policy blocks scripts, keep that policy and run the executable.
$p = Start-Process .\pyCME.exe -ArgumentList '--self-test-gpu "..\GPU 0" --device 0 --archive "..\pyCME-1.1.0-windows-x64.zip"' -WindowStyle Hidden -Wait -PassThru
$p.ExitCode

The check compares the installed files with the ZIP, runs both FFT methods
at 15 mode counts, then verifies the sweep and short holds. Read summary.md
and report.json. The raw, unaligned CPU and GPU errors are in trajectory.csv
and trajectory.svg. Crossing 1e-6 on the full sweep is diagnostic only.
Short holds must stay within 1e-6. Allow up to 2% change in breathing period
and 1% each in single-soliton peak, width and energy.
