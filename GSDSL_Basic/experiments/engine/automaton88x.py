"""Infer a finite radix automaton on the observed alphabet, with no hidden states.
All digit edges must have at least two observed transitions. Compile into old DSL."""
from collections import Counter,defaultdict
from gsdsl_stage7c import Graph,Edge,View,V,N,E,add,mul
from gsdsl_stage7e import norm
from filter87 import eq,neg,all_of

def graph(table,values,initial,offset=0,stride=16):
    b=len(table);k=len(values);n,q,*v=map(V,range(k+2));boundary=eq(E('mod',N,stride),0);active=neg(boundary)
    def lookup(i):return norm(add(*(mul(eq(i,j),v[j]) for j in range(k))))
    # Composition of functions on finite state set: register j stores
    # accumulated output for input state j. LSD digit prepends map on right.
    es=[Edge('H','H',(V(0),V(1)),guard=active),Edge('H','S',(add(V(0),1),add(V(0),1),*range(k)),guard=boundary)]
    for r,t in enumerate(table):es.append(Edge('S','S',(n,E('floor',q,b),*(v[j] for j in t)),guard=all_of(active,neg(eq(q,0)),eq(E('mod',q,b),r))))
    final=norm(add(*(mul(eq(v[initial],j),values[j]) for j in range(k))))
    es.append(Edge('S','H',(n,final),guard=all_of(active,eq(q,0))))
    init=values[initial if offset==0 else table[1][initial]]
    return View(Graph((('H',(offset,init),1),),tuple(es),(('H',V(1)),('S',0))),stride=stride)

def infer(a,stats):
    values=tuple(sorted(set(a)))
    if not 2<=len(values)<=4 or len(a)<15:return []
    out=[];ix={v:i for i,v in enumerate(values)};k=len(values)
    for off in (0,1):
        d={i+off:ix[x] for i,x in enumerate(a)}
        for b in (2,3,4):
            t={};count=Counter();valid=True
            for i,x in d.items():
                n,r=divmod(i,b)
                if n==0 or n not in d:continue
                key=(r,d[n]);count[key]+=1
                if key in t and t[key]!=x:valid=False;break
                t[key]=x
            stats['automata_checked']+=1
            if not valid or any(count[r,j]<2 for r in range(b) for j in range(k)):continue
            table=tuple(tuple(t[r,j] for j in range(k)) for r in range(b))
            for init in ([d[0]] if off==0 else range(k)):
                if table[0][init]!=init or table[1][init]!=d[1]:continue
                g=graph(table,values,init,off)
                if tuple(g.terms(len(a)))==tuple(a):out.append((g,'radix_automaton',table,off));stats['automata_fits']+=1
    return out

def infer_hidden(a,stats,cap=6,node_cap=12000):
    """Exact bounded prefix-tree state merging, with unknown hidden states.
    Canonical numbering by first appearance; all non-leading-zero digit edges
    must have two observations. Root 0 self-loop is a representation convention.
    Complete transitions only; no arbitrary completion of unobserved edges.
    """
    alphabet=tuple(sorted(set(a)))
    if len(a)<15 or not 2<=len(alphabet)<=4:return []
    out=[]
    for off in (0,1):
        for b in (2,3):
            for k in range(len(alphabet)+1,5): # separate observed-state lane already handles minimal alphabet size
                if len(a)+off-1<2*(b*k-1):continue
                results=[];nodes=0
                for init in ([a[0]] if off==0 else alphabet):
                    seq=list(a) if off==0 else [init]+list(a)
                    states=[0];labels=[init];trans={(0,0):0};counts=Counter()
                    def dfs(i):
                        nonlocal nodes
                        if nodes>=node_cap or len(results)>=cap:return
                        nodes+=1
                        if i==len(seq):
                            if len(labels)!=k or any((s,r) not in trans or ((s,r)!=(0,0) and counts[s,r]<2) for s in range(k) for r in range(b)):return
                            table=tuple(tuple(trans[s,r] for s in range(k)) for r in range(b));results.append((table,tuple(labels)))
                            return
                        n,r=divmod(i,b);key=(states[n],r);v=seq[i]
                        if key in trans:
                            j=trans[key]
                            if labels[j]!=v:return
                            states.append(j);counts[key]+=1;dfs(i+1);counts[key]-=1;states.pop();return
                        options=[j for j,u in enumerate(labels) if u==v]
                        if len(labels)<k:options.append(len(labels))
                        for j in options:
                            new=j==len(labels)
                            if new:labels.append(v)
                            trans[key]=j;states.append(j);counts[key]+=1
                            dfs(i+1)
                            counts[key]-=1;states.pop();del trans[key]
                            if new:labels.pop()
                    dfs(1)
                stats['hidden_state_nodes']+=nodes
                if nodes>=node_cap:stats['hidden_state_budget_exhausted']+=1
                for table,labels in results:
                    g=graph(table,labels,0,off)
                    if tuple(g.terms(len(a)))==tuple(a):out.append((g,'hidden_radix_automaton',table,off));stats['hidden_state_fits']+=1
                if results:break
    return out[:cap]
