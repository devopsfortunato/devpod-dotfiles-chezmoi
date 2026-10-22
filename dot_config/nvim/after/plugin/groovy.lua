local nvim_lsp = require("lspconfig")
require("lspconfig").groovyls.setup({
	filetypes = { "groovy" },
	cmd = {
		vim.fn.stdpath("data") .. "/mason/packages/groovy-language-server/groovy-language-server",
	},
	root_dir = nvim_lsp.util.root_pattern(".git", ".git/", "build.gradle", "pom.xml"),
})
