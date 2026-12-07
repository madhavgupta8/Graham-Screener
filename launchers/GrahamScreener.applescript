-- Graham Screener.app: starts the local dashboard without a Terminal window.
-- Build: osacompile -o "Graham Screener.app" launchers/GrahamScreener.applescript
-- The app must sit in the project folder (next to config.yaml).

on run
	set projectDir to do shell script "dirname " & quoted form of POSIX path of (path to me)
	set shellPrefix to "cd " & quoted form of projectDir & " && export PATH=\"$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:$PATH\" && "
	set findServer to "pgrep -f '[-]m src[.]web' || true"

	set alreadyRunning to (do shell script findServer) is not ""
	if not alreadyRunning then
		try
			do shell script shellPrefix & "command -v uv"
		on error
			display dialog "uv isn't installed. Install it from https://docs.astral.sh/uv/ and open Graham Screener again." buttons {"OK"} default button "OK" with icon stop
			return
		end try
		try
			do shell script shellPrefix & "uv sync --quiet"
		on error errText
			display dialog "Couldn't prepare the Python environment: " & errText buttons {"OK"} default button "OK" with icon stop
			return
		end try
		-- The server opens the browser itself once it is listening (--open).
		do shell script shellPrefix & "nohup .venv/bin/python -m src.web --open > outputs/web.log 2>&1 &"
		delay 1.5
		if (do shell script findServer) is "" then
			set logTail to do shell script shellPrefix & "tail -n 5 outputs/web.log || true"
			display dialog "The dashboard didn't start. Last lines of outputs/web.log:" & return & return & logTail buttons {"OK"} default button "OK" with icon stop
			return
		end if
	end if

	-- Address comes from config.yaml (web.host / web.port), the same place the server reads it.
	set dashboardUrl to do shell script shellPrefix & ".venv/bin/python -c 'from src.config import load_config; w = load_config()[\"web\"]; print(\"http://%s:%s/\" % (w[\"host\"], w[\"port\"]))'"
	if alreadyRunning then open location dashboardUrl
	repeat
		set answer to display dialog "The Graham Screener dashboard is running at " & dashboardUrl & return & return & "Choose Stop when you're done." buttons {"Open dashboard", "Stop"} default button "Open dashboard" with title "Graham Screener"
		if button returned of answer is "Stop" then exit repeat
		open location dashboardUrl
	end repeat
	do shell script "pkill -f '[-]m src[.]web' || true"
end run
