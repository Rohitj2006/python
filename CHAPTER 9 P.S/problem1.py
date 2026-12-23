f = open("poem.txt")
content = f.read()
if ("rohit" in content):
    print("YES it is :)")
else:
    print("Not found :(")

f.close()