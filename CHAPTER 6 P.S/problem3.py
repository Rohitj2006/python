spam = ["Make a lot of money","Buy Now","Suscribe this", "Click this"]
comment = input("Enter a comment : ")
if(comment in spam):
    print("SPAM")
else:
    print("Not a SPAM")