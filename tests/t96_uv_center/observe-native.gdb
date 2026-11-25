set pagination off
set confirm off
set print elements 0
handle SIGALRM nostop noprint pass
handle SIGPIPE nostop noprint pass
set $bi=0
set $hits=0
set $active=0
break *0x22e12b4
commands
silent
if *(unsigned int*)($x28+$x24)==2880 && *(unsigned int*)($x28+$x24+4)==1620
set $bi=$x24
printf "T96_INSTANCE instance=%#lx arena=%#lx\n",$bi,$x28
end
continue
end
break *0x2357848
condition 2 ($x23==302 || $x23==303) && ($x21==4 || $x21==16) && $bi!=0
commands
silent
set $active=0
set $fr=*(unsigned int*)($x28+$bi+12)
set $last=*(unsigned int*)($x28+$bi+16)
if $hits>0 && $fr>2
printf "T96_END next_frame=%u last=%u\n",$fr,$last
quit
end
if $fr==2
set $hits=$hits+1
set $active=1
enable 3 4 5 6
set $thread=1
set $block=$x23
set $count=$x21
set $meta=*(unsigned long*)($x28+$x24)
set $dest=$meta+2*$count*$block
set $source=*(unsigned long*)($x28+$x26+16)
set $flags=*(unsigned long*)($x28+$x26+24)
set $ctx=*(unsigned long*)($x28+$bi+448)
printf "T96_ENTRY call=%u instance=%#lx context=%#lx back=%#lx frame=%u last=%u block=%u count=%u meta=%#lx source=%#lx flags=%#lx packet=%#lx\n",$hits,$bi,$ctx,*(unsigned long*)($x28+$ctx+240),$fr,$last,$block,$count,$meta,$source,$flags,*(unsigned long*)($x28+$bi+192)
if $count==4
x/4wx $x28+$source
else
x/16wx $x28+$source
end
end
continue
end
break *0x2357c0c
commands
silent
if $active
set $addr=$x20+2*$x25
if $addr>=$dest && $addr+16<=$dest+2*$count
printf "T96_STORE_BEFORE call=%u kind=vector addr=%#lx width=16\n",$hits,$addr
x/8hx $x28+$addr
end
end
continue
end
break *0x2357c18
commands
silent
if $active
if $addr>=$dest && $addr+16<=$dest+2*$count
printf "T96_STORE_AFTER call=%u kind=vector addr=%#lx width=16\n",$hits,$addr
x/8hx $x28+$addr
if $x25+8>=$count
set $active=0
disable 3 4 5 6
end
end
end
continue
end
break *0x2357cdc
commands
silent
if $active
set $addr=$x20+2*$x23
if $addr>=$dest && $addr+2<=$dest+2*$count
printf "T96_STORE_BEFORE call=%u kind=scalar addr=%#lx width=2\n",$hits,$addr
x/1hx $x28+$addr
end
end
continue
end
break *0x2357d04
commands
silent
if $active
if $addr>=$dest && $addr+2<=$dest+2*$count
printf "T96_STORE_AFTER call=%u kind=scalar addr=%#lx width=2\n",$hits,$addr
x/1hx $x28+$addr
if $x23+1>=$count
set $active=0
disable 3 4 5 6
end
end
end
continue
end
disable 3 4 5 6
target remote 127.0.0.1:54996
continue
