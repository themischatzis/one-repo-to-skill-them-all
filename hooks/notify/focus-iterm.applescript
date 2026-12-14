on run argv
	tell application "iTerm"
		repeat with w in windows
			repeat with t in tabs of w
				repeat with s in sessions of t
					if unique id of s is item 1 of argv then
						select w
						select t
						select s
						activate
						return
					end if
				end repeat
			end repeat
		end repeat
	end tell
end run
