from pathlib import Path
W=Path(__file__).resolve().parents[2]
s=(W/'scripts/t2566/audit.py').read_text().replace('out/t2566-owners','out/t2567-final-owners').replace("task='T2566'","task='T2567'")
s=s.replace("new=R/'out/t2538/libvideocore-t2538.a'","new=R/'out/t2567-final/libvideocore-t2567.a'")
s=s.replace(" scope={'__file__'", " s=s.replace(\"obj=R/'out/t2538/backend.cpp.o'\",\"obj=R/'out/t2567/backend.cpp.o'\")\n scope={'__file__'")
exec(compile(s,str(W/'scripts/t2566/audit.py'),'exec'),{'__file__':str(W/'scripts/t2566/audit.py')})
