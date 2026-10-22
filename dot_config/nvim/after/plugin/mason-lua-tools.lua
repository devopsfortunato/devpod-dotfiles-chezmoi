local ensure_installed = {
	"prettier",
	"stylua",
	"yamlfmt",
	"shfmt",
}

-- Only ask Mason for tools whose language toolchain exists. A fresh machine
-- without Go or Rust should still start Neovim without failed-install noise.
if vim.fn.executable("go") == 1 then
	vim.list_extend(ensure_installed, { "goimports", "golines" })
end

local mason_tool_installer = require("mason-tool-installer")
mason_tool_installer.setup({
	ensure_installed = ensure_installed,
	run_on_start = true,
})
