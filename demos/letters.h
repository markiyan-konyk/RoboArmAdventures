#pragma once
#include <string>

// Single-stroke letters on a 4 x 6 grid. Each pair of digits is a point, each word a stroke.
// clang-format off
inline std::string strokes(char c) {
  switch (c) {
    case 'A': return "002640 1333";
    case 'B': return "00063645443303 3342413000";
    case 'C': return "4536160501103041";
    case 'D': return "00062644422000";
    case 'E': return "46060040 0333";
    case 'F': return "460600 0333";
    case 'G': return "45361605011030414323";
    case 'H': return "0006 4640 0343";
    case 'I': return "1636 2620 1030";
    case 'J': return "4641301001";
    case 'K': return "0600 4602 1340";
    case 'L': return "060040";
    case 'M': return "0006234640";
    case 'N': return "00064046";
    case 'O': return "010516364541301001";
    case 'P': return "00063645443303";
    case 'Q': return "010516364541301001 2240";
    case 'R': return "00063645443303 2340";
    case 'S': return "453616050413334241301001";
    case 'T': return "0646 2620";
    case 'U': return "060110304146";
    case 'V': return "062046";
    case 'W': return "0610233046";
    case 'X': return "0640 4600";
    case 'Y': return "062346 2320";
    case 'Z': return "06460040";
    case '0': return "010516364541301001 0145";
    case '1': return "152620";
    case '2': return "05163645440040";
    case '3': return "05163645443323334241301001";
    case '4': return "30360242";
    case '5': return "4606033342413000";
    case '6': return "4536160501103041423303";
    case '7': return "064610";
    case '8': return "13040516364544331302011030414233";
    case '9': return "4313040516364541301001";
    case '!': return "2622 2120";
    case '?': return "0516364544332322 2120";
    case '-': return "1333";
    case '.': return "2021";
    case '*': return "200305162536454320";  // a heart
    default: return "";
  }
}
