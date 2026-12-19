"""Numbers to spoken words, so the voice reads figures naturally."""
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

def int_words(n):
    n = int(n)
    if n < 0: return "minus " + int_words(-n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + int_words(n % 100))
    for div, name in ((10**12, "trillion"), (10**9, "billion"), (10**6, "million"), (1000, "thousand")):
        if n >= div: return int_words(n // div) + " " + name + ("" if n % div == 0 else " " + int_words(n % div))

def dec_words(x, places=1):
    """1.46 -> 'one point five' (places=1); 12.78 -> 'twelve point eight'; 6.0 -> 'six'."""
    x = round(abs(x), places)
    whole = int(x); frac = round(x - whole, places)
    if frac == 0: return int_words(whole)
    digits = f"{frac:.{places}f}".split(".")[1].rstrip("0")
    return int_words(whole) + " point " + " ".join(ONES[int(c)] for c in digits)

def pct_short(x):  # on-screen, 1 decimal
    return f"{x:+.1f}%"

def round_points(x):
    """Index points for speech/captions: nearest 10 above 100, else nearest 1."""
    a = abs(x); return int(round(a, -1)) if a >= 100 else int(round(a))

def ordinal_day(n):
    return {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}.get(n, int_words(n))
