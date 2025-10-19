" Maya LaTeX Support for Vim
" Add this to your .vimrc or create a separate plugin file

" Maya LaTeX file detection
augroup maya_latex
    autocmd!
    autocmd BufRead,BufNewFile */canonical/*/problem.tex setfiletype tex
    autocmd BufRead,BufNewFile */derived/*/problem.tex setfiletype tex
    autocmd BufRead,BufNewFile */variants/*/problem.tex setfiletype tex
augroup END

" Maya LaTeX specific settings
augroup maya_latex_settings
    autocmd!
    autocmd FileType tex if expand('%:p') =~ 'maya.*problem\.tex' | call SetupMayaLaTeX() | endif
augroup END

function! SetupMayaLaTeX()
    " Set local options for Maya LaTeX files
    setlocal wrap
    setlocal linebreak
    setlocal textwidth=80
    setlocal conceallevel=2
    setlocal concealcursor=nc
    
    " Maya-specific key mappings
    nnoremap <buffer> <F5> :call MayaValidate()<CR>
    nnoremap <buffer> <F6> :call MayaCompile()<CR>
    nnoremap <buffer> <F7> :call MayaCheck()<CR>
    nnoremap <buffer> <F8> :call MayaFormat()<CR>
    
    " Insert mode mappings for common patterns
    inoremap <buffer> \ans \ans
    inoremap <buffer> \sol \begin{solution}<CR><CR>\end{solution}<Esc>ki
    inoremap <buffer> \mcq \begin{tasks}(2)<CR>\task Option A<CR>\task Option B \ans<CR>\task Option C<CR>\task Option D<CR>\end{tasks}<Esc>
    inoremap <buffer> \tikz \begin{center}<CR>\begin{tikzpicture}<CR><CR>\end{tikzpicture}<CR>\end{center}<Esc>kki
    
    " Auto-completion for common LaTeX commands
    setlocal omnifunc=MayaLaTeXComplete
    
    echo "Maya LaTeX mode enabled"
endfunction

function! MayaValidate()
    let problem_dir = expand('%:p:h')
    execute '!maya latex validate ' . shellescape(problem_dir)
endfunction

function! MayaCompile()
    let problem_dir = expand('%:p:h')
    execute '!maya latex compile ' . shellescape(problem_dir) . ' --open'
endfunction

function! MayaCheck()
    let problem_dir = expand('%:p:h')
    execute '!maya latex check ' . shellescape(problem_dir)
endfunction

function! MayaFormat()
    let problem_dir = expand('%:p:h')
    execute '!maya latex format ' . shellescape(problem_dir) . ' --backup'
    edit!
endfunction

function! MayaLaTeXComplete(findstart, base)
    if a:findstart
        " Find the start of the word
        let line = getline('.')
        let start = col('.') - 1
        while start > 0 && line[start - 1] =~ '\a'
            let start -= 1
        endwhile
        return start
    else
        " Return completion matches
        let completions = []
        
        " Maya-specific completions
        if a:base =~ '^\\.*'
            let maya_commands = [
                \ '\ans',
                \ '\begin{solution}',
                \ '\begin{tasks}',
                \ '\task',
                \ '\textbf{Answer:}',
                \ '\underline{\hspace{3cm}}',
                \ '\begin{tikzpicture}',
                \ '\draw',
                \ '\node'
            \ ]
            
            for cmd in maya_commands
                if cmd =~ '^' . a:base
                    call add(completions, cmd)
                endif
            endfor
        endif
        
        return completions
    endif
endfunction

" Syntax highlighting enhancements for Maya
augroup maya_latex_syntax
    autocmd!
    autocmd FileType tex if expand('%:p') =~ 'maya.*problem\.tex' | call SetupMayaSyntax() | endif
augroup END

function! SetupMayaSyntax()
    " Highlight Maya-specific commands
    syntax match mayaAns '\\ans' containedin=ALL
    syntax match mayaTask '\\task' containedin=ALL
    
    " Define highlighting colors
    highlight mayaAns ctermfg=red guifg=red
    highlight mayaTask ctermfg=blue guifg=blue
endfunction

" Status line integration
function! MayaLaTeXStatus()
    if expand('%:p') =~ 'maya.*problem\.tex'
        return '[Maya LaTeX]'
    endif
    return ''
endfunction

" Add to status line (if using a custom status line)
" set statusline+=%{MayaLaTeXStatus()}

" Commands for manual execution
command! MayaValidate call MayaValidate()
command! MayaCompile call MayaCompile()
command! MayaCheck call MayaCheck()
command! MayaFormat call MayaFormat()

" Help text
command! MayaHelp echo "Maya LaTeX Commands:\n" .
    \ "F5 - Validate LaTeX\n" .
    \ "F6 - Compile to PDF\n" .
    \ "F7 - Check for issues\n" .
    \ "F8 - Format code\n" .
    \ "Insert mode shortcuts:\n" .
    \ "\\ans - Insert \\ans\n" .
    \ "\\sol - Insert solution environment\n" .
    \ "\\mcq - Insert MCQ template\n" .
    \ "\\tikz - Insert TikZ template"