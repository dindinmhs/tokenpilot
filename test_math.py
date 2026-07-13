"""Quick math solver verification script."""
from solvers import _math_deterministic

tests = [
    ("What is 424 + 686?", "1110"),
    ("An item costs $71. It has a 30% discount applied, then 8% sales tax is added to the discounted price. What is the final price, rounded to 2 decimal places?", "53.68"),
    ("Pipe A can fill a pool in 6 hours. Pipe B can fill the same pool in 4 hours. If both pipes are opened together, how many hours will it take to fill the pool? Answer as a decimal rounded to 1 decimal place.", "2.4"),
    ("A price is increased by 20%, then decreased by 20%, then increased by 10%. If the original price was $200, what is the final price?", "$211.20"),
    ("You invest $1000. In year 1 it grows by 5%, in year 2 by 8%, in year 3 it shrinks by 3%. What is the final amount, rounded to 2 decimal places?", "$1099.98"),
    ("A tank starts with 480 liters. It drains at 8 liters per minute for 15 minutes, then is refilled at 12 liters per minute for 20 minutes, then drains again at 5 liters per minute for 10 minutes. How many liters are in the tank now?", "550"),
    ("An item costs $257. It has a 10% discount applied, then 8% sales tax is added to the discounted price. What is the final price, rounded to 2 decimal places?", "249.80"),
    ("An item costs $84. It has a 25% discount applied, then 7% sales tax is added to the discounted price. What is the final price, rounded to 2 decimal places?", "67.41"),
    ("What is 116 + 394?", "510"),
    ("What is 69 + 94?", "163"),
    ("An item costs $299. It has a 15% discount applied, then 5% sales tax is added to the discounted price. What is the final price, rounded to 2 decimal places?", "266.86"),
    ("An item costs $75. It has a 15% discount applied, then 5% sales tax is added to the discounted price. What is the final price, rounded to 2 decimal places?", "66.94"),
    ("An item costs $103. It has a 15% discount applied, then 8% sales tax is added to the discounted price. What is the final price, rounded to 2 decimal places?", "94.55"),
]

all_pass = True
for prompt, expected in tests:
    result = _math_deterministic(prompt)
    r_str = str(result) if result is not None else "None"
    status = "PASS" if r_str == expected else "FAIL"
    if status == "FAIL":
        all_pass = False
    print(f"  {status}: got={r_str:>12s}  expected={expected:>12s}")

print(f"\n{'ALL TESTS PASSED' if all_pass else 'SOME TESTS FAILED'}")
