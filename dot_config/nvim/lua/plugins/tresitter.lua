return {
	"nvim-treesitter/nvim-treesitter",
	lazy = false,
	build = ":TSUpdate",
	config = function()
		local parsers = {
			"groovy",
			"markdown",
			"markdown_inline",
			"java",
			"lua",
			"vim",
			"vimdoc",
			"query",
			"javascript",
			"html",
			"yaml",
			"rust",
			"go",
			"json",
			"python",
		}
		require("nvim-treesitter").install(parsers)

		-- The current nvim-treesitter API does not enable highlighting for us.
		-- Start it when a supported filetype opens; `pcall` keeps the first
		-- launch usable while parsers are still downloading.
		vim.api.nvim_create_autocmd("FileType", {
			pattern = parsers,
			callback = function()
				pcall(vim.treesitter.start)
			end,
		})
	end,
}
