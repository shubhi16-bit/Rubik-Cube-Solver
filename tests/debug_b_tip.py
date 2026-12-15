from puzzle_engine import SOLVED_STATES, apply_move, is_solved

s0 = SOLVED_STATES["pyraminx"]
for mv in ("b", "b'"):
    s1 = apply_move("pyraminx", s0, mv)
    print(mv, "changed indices:", [i for i in range(36) if s1[i] != s0[i]])

end = "FFFFFFFFFLLLLDLLLLRRRRRRRRLRDDDDDDDD"
for mv in ("b", "b'"):
    res = apply_move("pyraminx", end, mv)
    print("end +", mv, "solved?", is_solved("pyraminx", res), res[13], res[26], res[27])
