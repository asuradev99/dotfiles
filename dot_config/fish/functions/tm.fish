function tm --d "sends a file to the trash" -a cmd
    if test $cmd = 'empty' 
        echo "Emptying trash ............... "
        rm -rfi ~/.local/share/Trash/files/*
        return
    end
    mv $argv ~/.local/share/Trash/files
end
