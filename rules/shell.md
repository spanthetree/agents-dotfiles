## Shell

On my machines, zsh sets `noclobber` and aliases `cp`, `mv` and `rm` to `-i`. Commands you run get both, so `>`
fails on an existing file, and `cp`, `mv` and `rm` ask, get no answer and leave the old file in place. When you mean to
overwrite or delete, use `>|`, `\cp -f`, `\mv -f` and `\rm -f`. Quote globs meant for the command
(`--include='*.py'`): zsh stops at one that matches no file.
