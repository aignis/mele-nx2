"""Incremental progress protocol; stale log tails must never reset the watchdog."""
import re
class Lines:
 def __init__(self):self.pending=''
 def feed(self,chunk):
  text=self.pending+chunk;parts=text.split('\n');self.pending=parts.pop();return '\n'.join(parts)
class Progress:
 def __init__(self,start):self.last=start;self.blocks=0;self.flips=0
 def feed(self,text,now):
  for m in re.finditer(r'E2_PROGRESS .*?blocks=(\d+) flips=(\d+)',text):
   b,f=map(int,m.groups())
   if b>self.blocks or f>self.flips:self.last=now
   self.blocks=max(b,self.blocks);self.flips=max(f,self.flips)
 def stalled(self,now):return now-self.last>=120
