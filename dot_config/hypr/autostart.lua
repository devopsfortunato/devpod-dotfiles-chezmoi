-- Extra autostart processes.
-- o.launch_on_start("my-service")

-- ZCode session on workspace 3 (pinned via window rule in hyprland.lua).
o.launch_on_start("zcode")

-- X (webapp) on workspace 5 (pinned via window rule in hyprland.lua).
o.exec_on_start("omarchy-launch-webapp https://x.com/")

-- Hermes desktop on workspace 6 (pinned via window rule in hyprland.lua).
o.launch_on_start("hermes desktop")

-- Ghostty terminal on workspace 1 (pinned via window rule in hyprland.lua).
o.launch_on_start("ghostty")

-- Obsidian on workspace 2 (pinned via window rule in hyprland.lua).
o.launch_on_start("obsidian")

-- OBS Studio on workspace 7 (pinned via window rule in hyprland.lua).
o.launch_on_start("obs")

-- Zen browser on workspace 2 (pinned via window rule in hyprland.lua).
o.launch_on_start("zen")

-- Telegram on workspace 5 (pinned via window rule in hyprland.lua).
o.launch_on_start("org.telegram.desktop")

-- YouTube (webapp) on workspace 4 (pinned via window rule in hyprland.lua).
o.exec_on_start("omarchy-launch-webapp https://youtube.com/")
