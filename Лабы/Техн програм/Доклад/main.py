from itertools import groupby
from random import Random
from string import ascii_lowercase

# 2.1. [0xfor _ in 'abc'] читается как [0xf or (_ in 'abc')].
# 0xf равно 15. or возвращает его и пропускает правую часть.
# Слитная запись в CPython 3.12 вызывает SyntaxWarning.
print('2.1:', [0xf or ('a' in 'abc')])  # [15]

# 2.2. После * аргументы передаются по имени.
def add(*, a, b):
    return a + b
print('2.2:', add(a=2, b=3))
# add(2, 3)  # TypeError

# 2.3. == сравнивает значения, is проверяет, один ли это объект.
# CPython повторно использует маленькие целые. int('300000') создаёт
# отдельные объекты, а одинаковые литералы в одном блоке могут объединяться.
a, b = 1, 1
c, d = int('300000'), int('300000')
print('2.3:', a is b, c is d)  # True False
a, b = 'py', 'py'  # Здесь CPython использует один объект для двух литералов.
c = ''.join(['p', 'y'])  # join создаёт новую строку.
print('2.3:', a is b, a == c, a is c)  # True True False

# 2.4. Срез берёт каждую третью букву, начиная с i. Выражение из 19 символов.
for i, word in enumerate(('much', 'code', 'wow')):
    assert 'mcwuoocdwhe'[i::3] == word

# 2.5. += расширяет список элементами строки.
lst = ['a', 'b', 'c']
lst += 'd'
print('2.5:', lst)
# lst + 'd'  # TypeError: для + нужен список справа.
# lst += 42  # TypeError: число нельзя перебрать.
# Случайные данные для проверок. Фиксированный seed повторяет примеры.
rng = Random(42)
numbers = [rng.randint(-5, 5) for _ in range(12)]
word = ''.join(rng.choices('ABC', k=15))

# 3.1. Преобразовать строки в целые числа.
s = [str(n) for n in numbers]
result = []
for value in s:
    result.append(int(value))
print('3.1:', [int(value) for value in s])

# 3.2. Посчитать разные элементы.
s = numbers
seen = []
for value in s:
    if value not in seen:
        seen.append(value)
print('3.2:', len(set(s)))

# 3.3. Обратить последовательность. Срез вызывается без функций.
s = word
result = ''
for char in s:
    result = char + result
print('3.3:', s[::-1])

# 3.4. Найти все индексы элемента x.
s, x = numbers, numbers[0]
result = []
for i in range(len(s)):
    if s[i] == x:
        result.append(i)
print('3.4:', [i for i, value in enumerate(s) if value == x])

# 3.5. Сложить элементы с чётными индексами.
result = 0
for i in range(0, len(s), 2):
    result += s[i]
print('3.5:', sum(s[::2]))

# 3.6. Найти первую строку максимальной длины. Для [] результат None.
s = [word[:rng.randint(0, len(word))] for _ in range(5)]
longest = None
for value in s:
    if longest is None or len(value) > len(longest):
        longest = value
print('3.6:', max(s, key=len, default=None))

# 3.7. Проверить, делится ли положительное целое на сумму цифр.
def is_harshad(n):
    return n > 0 and n % sum(int(digit) for digit in str(n)) == 0
n = rng.randint(1, 1000)
digits_sum = 0
for digit in str(n):
    digits_sum += int(digit)
print(f'3.7: {n} → {is_harshad(n)}')
assert is_harshad(18) and not is_harshad(19) and not is_harshad(0)

# 3.8. Случайная строка длиной от 0 до limit включительно.
limit = 10
rng = Random(7)
letters = []
for _ in range(rng.randint(0, limit)):
    letters.append(rng.choice(ascii_lowercase))
rng = Random(7)
text = ''.join(rng.choice(ascii_lowercase) for _ in range(rng.randint(0, limit)))
assert len(text) <= limit
print('3.8:', repr(text))

# 3.9. RLE считает соседние символы в каждой группе.
def rle_encode(s):
    return [(char, sum(1 for _ in group)) for char, group in groupby(s)]
runs = []
for char in word:
    if runs and runs[-1][0] == char:
        runs[-1] = (char, runs[-1][1] + 1)
    else:
        runs.append((char, 1))
assert rle_encode(word) == runs
print('3.9:', rle_encode('ABBCCCDEF'))

# В 3.1–3.6 однострочники удобны: стандартные операции легко прочитать.
# В 3.7–3.9 цикл удобнее, когда нужно объяснить промежуточные шаги.
