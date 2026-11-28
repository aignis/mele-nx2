"""Extend the generated mapping plan with decoded PM4 output pages."""
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent

def apply(harness):
    p=harness/'main.cpp';s=p.read_text();assert 'T853_ADDED_BACKING' not in s
    # Definitions follow check()/trace() and the capture parser.
    anchor='int main(int argc,char** argv){';assert s.count(anchor)==1
    s=s.replace(anchor,'#include "t853_pm4.h"\n'+anchor)
    anchor='  auto require_mapped=';assert s.count(anchor)==1
    s=s.replace(anchor,(HERE/'t853_ranges.inc').read_text()+anchor)
    shutil.copy2(HERE/'t853_pm4.h',harness/'t853_pm4.h');p.write_text(s)

if __name__=='__main__':apply(HERE.parents[1]/'out/t772/harness')
