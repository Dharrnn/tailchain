import sys
n=int(sys.argv[1]); out=sys.argv[2]
with open(out+"-nodes.csv","w") as f:
    f.write("leg_id:ID(Leg),tail:string,dep:int\n")
    for i in range(n): f.write(f"{i},T{i//40},{i%40}\n")
with open(out+"-rels.csv","w") as f:
    f.write(":START_ID(Leg),:END_ID(Leg)\n")
    for i in range(n-1):
        if (i+1)%40: f.write(f"{i},{i+1}\n")
