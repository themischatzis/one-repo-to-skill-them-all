tell application "System Events" to set appId to bundle identifier of first application process whose frontmost is true
if appId is "com.googlecode.iterm2" then
	tell application "iTerm" to return appId & ":" & (unique id of current session of current window)
end if
return appId
