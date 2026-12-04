// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
// Queue success transfers ownership before any fallible journal action.
namespace ProbeLifetime {
template<class Record> bool Submitted(int result, bool& submitted, bool& pending, Record record) {
 if(result==0){submitted=true;pending=true;}
 return record(result);
}
inline bool Retain(bool submitted,bool complete){return submitted&&!complete;}
}
