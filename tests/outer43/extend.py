from evolve import create,T
s=create().replace('def compile_model(m):','def early(m):')
print(s+'\n'+(T/'late.py').read_text(),end='')
