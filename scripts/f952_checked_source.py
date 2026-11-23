"""Fail-closed source rewriting: each expected literal/regex must occur exactly once."""
import re
AUDIT = []
class CheckedSource(str):
    def __new__(cls, value, label='source'):
        obj = super().__new__(cls, value)
        obj.label = label
        return obj
    def __getitem__(self, key):
        value = super().__getitem__(key)
        return CheckedSource(value, self.label) if isinstance(key, slice) else value
    def __add__(self, other): return CheckedSource(str.__add__(self, other), self.label)
    def __radd__(self, other): return CheckedSource(str.__add__(other, self), self.label)
    def replace(self, old, new, count=-1):
        if count not in (-1, 1): raise ValueError('only single-occurrence rewrites supported')
        found = self.count(old)
        if not old or found != 1:
            raise ValueError(f'{self.label}: expected exactly one literal occurrence; got {found}: {old!r}')
        AUDIT.append(dict(kind='literal', label=self.label, pattern=old, replacement=new, input=str(self)))
        return CheckedSource(str.replace(self, old, new, 1), self.label)
def sub_once(pattern, replacement, text):
    found = len(list(re.finditer(pattern, text)))
    if found != 1:
        raise ValueError(f'{getattr(text, "label", "source")}: expected exactly one regex occurrence; got {found}: {pattern!r}')
    AUDIT.append(dict(kind='regex', label=getattr(text, 'label', 'source'), pattern=pattern, replacement=replacement, input=str(text)))
    return CheckedSource(re.sub(pattern, replacement, text, count=1), getattr(text, 'label', 'source'))
