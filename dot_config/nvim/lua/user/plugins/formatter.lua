return {
	"mhartington/formatter.nvim",
	config = function()
		--keybinds
		vim.cmd([[
            nnoremap <silent> <leader>f :Format<CR>
            nnoremap <silent> <leader>F :FormatWrite<CR>
        ]])
		-- Utilities for creating configurations
		local util = require("formatter.util")
		-- Provides the Format, FormatWrite, FormatLock, and FormatWriteLock commands
		require("formatter").setup({
			-- Enable or disable logging
			logging = true,
			-- Set the log level
			log_level = vim.log.levels.WARN,
			-- All formatter configurations are opt-in
			filetype = {
				-- Formatter configurations for filetype "lua" go here
				-- and will be executed in order
				rust = {
					require("formatter.filetypes.rust").rustfmt,
				},
				lua = {
					-- "formatter.filetypes.lua" defines default configurations for the
					-- "lua" filetype
					require("formatter.filetypes.lua").stylua,
				},
				tex = {
					require("formatter.filetypes.latex").latexindent,
				},

                cpp = {
                    require("formatter.filetypes.cpp").clangformat,
                    function()
                        return {
                            exe = 'clang-format',
                            args = {
                                "--assume-filename",
                                util.escape_path(util.get_current_buffer_file_name()),
                                "--style={BasedOnStyle: llvm, IndentWidth: 4}",
                            },
                            stdin = true, 
                            try_node_modules=true,
                        }
                    end
                },

				-- Use the special "*" filetype for defining formatter configurations on
				-- any filetype
				["*"] = {
					-- "formatter.filetypes.any" defines default configurations for any
					-- filetype
					require("formatter.filetypes.any").remove_trailing_whitespace,
				},
			},
		})
	end,
}
