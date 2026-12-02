import os, sys, subprocess, site, shutil
import urllib.request
from importlib.util import find_spec

def ensure_modules (*args) :
	if find_spec('pip') is None :
		url = "https://bootstrap.pypa.io/get-pip.py"
		with urllib.request.urlopen(url) as response :
			status = response.status
			body = response.read().decode("utf-8")
			with open('get-pip.py', 'w', encoding='utf-8') as fo :
				fo.write(body)
			subprocess.run([sys.executable, "get-pip.py"], check=True)
			root = os.path.join(os.path.dirname(sys.executable))
			for fn in os.listdir(root) :
				if fn.endswith('._pth') :
					with open(os.path.join(root,fn),'a') as fo :
						fo.write("\nimport site\n")
					break

	for package in args :
		if find_spec(package) is None :
			subprocess.run([sys.executable, "-m", "pip", "install", package])
			site.main()

def set_default (folder, target) :
	if not os.path.isfile(os.path.join(folder, target)) :
		opts=[]
		for opt in os.listdir(folder) :
			opts.append(opt)
			print(f"{len(opts)}. {opt}")
		opt = opts[int(input('choose default configuration: '))-1]
		shutil.copy2(os.path.join(folder,opt), os.path.join(folder,target))
