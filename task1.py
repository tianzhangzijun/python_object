print("===== 简单计算器 =====")
print("1. 加法")
print("2. 减法")
print("3. 乘法")
print("4. 除法")

choice = input("请选择运算 (1/2/3/4): ")
a = int(input("请输入第一个数字: "))
b = int(input("请输入第二个数字: "))

if choice == '1':
    result = a + b
    print("结果是:", result)
elif choice == '2':
    result = a - b
    print("结果是:", result)
elif choice == '3':
    result = a * b
    print("结果是:", result)
elif choice == '4':
    if b == 0:
        print("你的输入无效！")
    else:
        result = a / b
        print("结果是:", result)
else:
    print("无效的选择！")
