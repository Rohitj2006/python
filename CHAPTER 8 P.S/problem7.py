def rem(l,word):
    n=[]
    for item in l:
        if not(item==word):
            n.append(item.strip(word))
    return n
l = [ 'Rohit','Raja','shaurya', 'rohan', 'ankit']
print(rem(l , 'an'))