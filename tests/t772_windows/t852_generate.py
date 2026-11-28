"""Install the T852 observer in generated harness source, with no mapping changes."""
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent

def apply(harness):
    shutil.copy2(HERE/'t852_av.h',harness/'t852_av.h')
    p=harness/'main.cpp';s=p.read_text()
    assert 'T852::install' not in s
    anchor='int main(int argc,char** argv){'
    assert s.count(anchor)==1
    s='#include "t852_av.h"\n'+s.replace(anchor,anchor+'\n T852::install();')
    p.write_text(s)

if __name__=='__main__':
    apply(HERE.parents[1]/'out/t772/harness')
