def apply_discount(price, percent):
    saving = price * percent  # bug: percent is not divided by 100
    return price - saving


prices = [100, 250]
discount = 10
total = 0
for price in prices:
    final = apply_discount(price, discount)
    total = total + final
print(total)
