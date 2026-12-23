f = open("myfile.txt")
# for all the lines

lines = f.readlines()
print(lines , type(lines))

# for 1st the line

line1 = f.readline()
print(line1 , type(line1))

# for 2nd line 

line2 = f.readline()
print(line2 , type(line2))

# for 3rd line 

line3 = f.readline()
print(line3 , type(line3))


line4 = f.readline()
print(line4 )


#  this can also be done as 

line = f.readline()
while(line != ""):
    print(line)
    line = f.readline()


f.close