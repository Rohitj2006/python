f = open("reading.txt")
print(f.read())
f.close()

# this can be also written as 

with open("reading.txt") as f :
    print(f.read())
