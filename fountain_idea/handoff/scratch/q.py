import sys; sys.argv=["m.py",sys.argv[1],sys.argv[2],"x","width"]; exec(open("m.py").read())
import time; t=time.time(); print("strong, fading +10 dB:",sum(one(("fade",10,s)) for s in range(20)),"/20",round((time.time()-t)/20,2),"s each")
