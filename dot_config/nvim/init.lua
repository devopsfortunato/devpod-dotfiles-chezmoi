vim.g.mapleader = " "
vim.g.maplocalleader = " "

-- Omarchy ships LazyVim specs, but this config imports its own plugin tree
-- directly. Suppress LazyVim's import-order warning on Omarchy.
vim.g.lazyvim_check_order = false

-- vim-dadbod-ui removes these keys without checking whether they exist. Seed
-- them so a fresh Neovim does not report E716 during startup.
local db_ui_icons = vim.g.db_ui_icons or {}
if db_ui_icons.expanded == nil then
	db_ui_icons.expanded = {}
end
if db_ui_icons.collapsed == nil then
	db_ui_icons.collapsed = {}
end
vim.g.db_ui_icons = db_ui_icons

local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"
if not vim.uv.fs_stat(lazypath) then
	vim.fn.mkdir(vim.fn.fnamemodify(lazypath, ":h"), "p")
	local out = vim.fn.system({
		"git",
		"clone",
		"--filter=blob:none",
		"https://github.com/folke/lazy.nvim.git",
		"--branch=stable", -- latest stable release
		lazypath,
	})
	if vim.v.shell_error ~= 0 then
		vim.api.nvim_err_writeln("Failed to clone lazy.nvim:\n" .. out)
		os.exit(1)
	end
end
vim.opt.rtp:prepend(lazypath)

---@type string -- Path of the neovim config folder (`~/.config/nvim`).
NeovimPath = vim.fn.stdpath("config")
-- Set global variables for vimscript env
vim.api.nvim_set_var("NeovimPath", NeovimPath)

require("lazy").setup("plugins", opts)
require("devfortunato")
require("utils")
-- <c-k> is my expansion key
-- this will expand the current item or jump to the next item within the snippet.
--
