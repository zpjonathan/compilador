"""FASE 4A: generación de código intermedio en cuádruplos."""
#recorre el AST ya valido semanticamente y lo ytraduce a una secuencia lineal de instruciones en formato
#(op,arg1,arg2,result (quad)resolviendo ambitos,nombres internos sin coliciones y conversiones implicitas de int a float (itof))
from dataclasses import dataclass
from typing import Dict, List, Optional

@dataclass
# estructura de quad  y estado inicial de intermediatecodegenerator
class Quad:#representa un cuadruplo con operador(op) hasta dos operadores(arg1,arg2) y destino (result)
    op: str
    arg1: Optional[str] = None
    arg2: Optional[str] = None
    result: Optional[str] = None
    def __str__(self):
        return f"({self.op}, {self.arg1 or ''}, {self.arg2 or ''}, {self.result or ''})"

class IntermediateCodeGenerator:
    BINARY_OPS={'+','-','*','/','<','>','<=','>=','==','!='}
    def __init__(self):
        self.code=[]; self.temp_count=0; self.label_count=0  # lista de cuadruplos emitidos
        self.types={'':{}}; self.return_types={}; self.current_function=''  #guarda tipos de retorno y la tupla del tipo de parametro de cada funcion
        self.env=[]; self.global_names={}; self.rename_count=0; self.param_types={}; self.source_names=set(); self.generated_names=set()
# env :pilas de dicionario,nombrefuente,nombre_interno , para los ambitos locales
 #global-name:mapea nombre de variables globales a su nombre interno
 #source-name:evita coliciones cuando se renombra variables sombreada o nombres parecido a temporales

 #----------------------------------------------------------------------------------------------------------------
 #TEMPORALES,ETIQUETAS Y GESTION  DE NOMBRE /AMBITO
 #----------------------------------------------------------------------------------------------------------
 #emit,new_temp,new_label:agregan un cuadriplo a sef.code
    def emit(self,op,a1=None,a2=None,r=None): self.code.append(Quad(op,a1,a2,r))
    def new_temp(self,typ='int'): #crea un temporal y registra su tipo en el ambito actual (new_labl)
        self.temp_count+=1; name=f't{self.temp_count}'; self.types.setdefault(self.current_function,{})[name]=typ; return name
    
    def new_label(self): self.label_count+=1; return f'L{self.label_count}'

    def safe_name(self,name):# si una variable del codigo fuente se llama igual que untemporal lo renombra,para no
        #chocar con los temporales generados
        if name.startswith('t') and name[1:].isdigit():
            while True:
                self.rename_count+=1
                candidate=f'v_{name}_{self.rename_count}'
                if candidate not in self.source_names and candidate not in self.generated_names:
                    self.generated_names.add(candidate)
                    return candidate
        return name
    def fresh_shadow_name(self,name):#le asigna un nombre unico para no compartir posicion de memoria en el codigo intermedio
        while True:
            self.rename_count+=1
            candidate=f'{name}_scope{self.rename_count}'
            if candidate not in self.source_names and candidate not in self.generated_names:
                self.generated_names.add(candidate)
                return candidate
    
    #resolve,declare_name: busca un nombre desde el ambito local mas interno
    def resolve(self,name):
        for scope in reversed(self.env):
            if name in scope: return scope[name]
        return self.global_names.get(name,name)
    def decl_name(self,name,typ):
        # Evita que una variable local sombreada comparta ubicación con otra.
        visible=any(name in scope for scope in self.env)
        if self.current_function == '' and name in self.global_names:
            internal=self.global_names[name]# asigna el nombre interno adecuado al declarar una variable
        elif visible:
            internal=self.fresh_shadow_name(name)
        else: internal=self.safe_name(name)
        self.env[-1][name]=internal
        self.types.setdefault(self.current_function,{})[internal]=typ # aqui donde guarda su tipo
        return internal
    #-------------------------------------------------------------------
    #PREPARACION Y PUNTO DE ENTRADA
    #-------------------------------------------------------------------

    def prepare(self,ast):#recorre todo el AST para recolectar en source name todos los identificadores usados
        # y registra las variables globales y firma
      
        def collect(node):
            if node.kind in ('DeclVariable','DeclFuncion','Parametro','Id','Asignacion','Llamada') and node.value is not None:
                self.source_names.add(node.value)
            for child in node.children: collect(child)
        collect(ast)
        for node in ast.children:
            if node.kind=='DeclVariable':
                typ=node.children[0].value; self.global_names[node.value]=self.safe_name(node.value); self.types[''][self.global_names[node.value]]=typ
            elif node.kind=='DeclFuncion':
                name=node.value; self.return_types[name]=node.children[0].value; self.types[name]={}
                self.param_types[name]=tuple(p.children[0].value for p in node.children[1].children)

    def generate(self,ast): # inicia el estado llama a prepare y exige que exista main sin parametro y genera el codigo
        self.code=[]; self.temp_count=0; self.label_count=0; self.rename_count=0
        self.types={'':{}}; self.return_types={}; self.param_types={}; self.global_names={}; self.env=[]; self.current_function=''; self.source_names=set(); self.generated_names=set()
        self.prepare(ast)
        if 'main' not in self.return_types: raise ValueError("El programa debe declarar una función 'main'.")
        if ast_function(ast,'main').children[1].children: raise ValueError("La función 'main' no debe recibir parámetros.")
        # Inicializadores globales antes de ejecutar main.
        self.env=[{}]
        for n in ast.children:
            if n.kind=='DeclVariable': self.statement(n)
        self.env=[]
        for n in ast.children:
            if n.kind=='DeclFuncion': self.function(n)
        self.emit('call','main','0',None); self.emit('halt')
        return self.code,self.types,self.return_types
    
    def convert_value(self, value, from_type, to_type): #si un valor es int y el contexto espera un float se genera  un cuadruplo
        """Inserta la conversión int -> float cuando el contexto la requiere."""
        if from_type == 'int' and to_type == 'float':
            temp=self.new_temp('float'); self.emit('itof',value,None,temp); return temp
        return value
    
    def function(self,node): #configura el ambito de la funcion y sus parametros emite func, recorre las sentencias del cuerpo
        name=node.value; self.current_function=name; params=node.children[1]
        param_names=[]; self.env=[{}]
        for p in params.children:
            pname=self.safe_name(p.value); self.env[0][p.value]=pname; param_names.append(pname)
            self.types[name][pname]=p.children[0].value
        self.emit('func',name,', '.join(param_names),None)
        for st in node.children[2].children: self.statement(st)
        if self.return_types[name]=='void' and (not self.code or self.code[-1].op!='return'): self.emit('return')
        self.emit('end_func',name)
        self.env=[]; self.current_function=''

#------------------------------------------------------------
#GENERACION DE SENTENCIA
#----------------------------------------------------------------------
    def statement(self,n):
        k=n.kind
        if k=='DeclVariable':#obtiene el nombre interno con decl_name evalua el inicializador o usa un valor por defecto
            typ=n.children[0].value; target=self.decl_name(n.value,typ); init=n.children[1].children[0] if len(n.children)>1 else None
            if init is not None:
                val=self.expression(init)
                val=self.convert_value(val, self.expr_type(init), typ)
            else:
                val={'int':'0','float':'0.0','string':'\"\"'}.get(typ, '0')
            self.emit('=',val,None,target)

        elif k=='Bloque': # abre un nuevo diccionario e self.env y lo desapila al salir
            self.env.append({})
            for c in n.children: self.statement(c)
            self.env.pop()
        elif k=='If':
            cond=n.children[0].children[0]; val=self.expression(cond); otherwise=self.new_label(); end=self.new_label()
            self.emit('if_false',val,None,otherwise); self.statement(n.children[1].children[0])
            if len(n.children)>2:
                self.emit('goto',None,None,end); self.emit('label',None,None,otherwise); self.statement(n.children[2].children[0]); self.emit('label',None,None,end)
            else: self.emit('label',None,None,otherwise)

        elif k=='While':#coloca el label_start,evalua la condicion,salta a end si es falsa
            start=self.new_label(); end=self.new_label(); self.emit('label',None,None,start)
            val=self.expression(n.children[0].children[0]); self.emit('if_false',val,None,end)
            self.statement(n.children[1].children[0]); self.emit('goto',None,None,start); self.emit('label',None,None,end)
        
        elif k=='For': # crea un ambito propio y lo ejecuta inicio (declaracion o exprecion)evalua condicio

            self.env.append({})  # el inicializador y el cuerpo comparten el ámbito del for
            try:
                start=self.new_label(); end=self.new_label()
                wrappers={child.kind:child for child in n.children[:-1]}
                init=wrappers.get('Inicio'); cond=wrappers.get('Condicion'); step=wrappers.get('Paso')
                if init:
                    first=init.children[0]
                    if first.kind=='DeclVariable': self.statement(first)
                    else: self.expression(first)
                self.emit('label',None,None,start)
                if cond:
                    value=self.expression(cond.children[0]); self.emit('if_false',value,None,end)
                self.statement(n.children[-1].children[0])
                if step: self.expression(step.children[0])
                self.emit('goto',None,None,start); self.emit('label',None,None,end)
            finally:
                self.env.pop()
        elif k=='Return': # evalua la expresion de retorno si existe,la convierte al tipo de retorno de la funcion actual y la emite
            val=self.expression(n.children[0]) if n.children else None
            if val is not None:
                val=self.convert_value(val, self.expr_type(n.children[0]), self.return_types[self.current_function])
            self.emit('return',val)
        elif k in ('Asignacion','OpBinaria','OpUnaria','Llamada','Id','Entero','Flotante','Cadena','Booleano'): self.expression(n)

#-----------------------------------------------------------------------------------------------
# CALCULO DE TIPOS,EXPRECIONES, Y UTILIDADES
#----------------------------------------------------------------------------------------------
    def expr_type(self,n):# calcula el tipo de una expresion,sin emitir el cuadruplo nuevo
        k=n.kind
        if k in ('Entero','Booleano'): return 'int'
        if k=='Flotante': return 'float'
        if k=='Cadena': return 'string'
        if k=='Id':
            name=self.resolve(n.value); return self.types.get(self.current_function,{}).get(name,self.types[''].get(name,'int'))
        if k=='Asignacion':
            target=self.resolve(n.value)
            return self.types.get(self.current_function,{}).get(target,self.types[''].get(target,'error'))
        if k=='OpUnaria': return self.expr_type(n.children[0])
        if k=='OpBinaria':
            a,b=map(self.expr_type,n.children)
            if n.value=='+' and a==b=='string': return 'string'
            return 'int' if n.value in ('<','>','<=','>=','==','!=') else ('float' if n.value=='/' or 'float' in (a,b) else 'int')
        if k=='Llamada': return self.return_types.get(n.value,'void')
        return 'int'

    
    def expression(self,n):#genera el codigo para cada expresion y devuelve la referencia literal,nombre de variable
        #o temporal donde queda su valor
        k=n.kind
        if k=='Entero': return n.value
        if k=='Flotante': return n.value
        if k=='Cadena': return n.value
        if k=='Booleano': return '1' if n.value=='true' else '0' 
        if k=='Id': return self.resolve(n.value)
        if k=='Asignacion': # evalua el lado derecho comvierte si es necesario
            target=self.resolve(n.value); v=self.expression(n.children[0]); typ=self.types.get(self.current_function,{}).get(target,self.types[''].get(target,'int'))
            v=self.convert_value(v, self.expr_type(n.children[0]), typ)
            self.emit('=',v,None,target); return target
        if k=='OpUnaria': #genera neg hacia un temporal
            v=self.expression(n.children[0]); t=self.new_temp(self.expr_type(n)); self.emit('neg',v,None,t); return t
        
        if k=='OpBinaria':#combierte el operador entero co itof antes de omitir la operacion binaria en un temporal
            a=self.expression(n.children[0]); b=self.expression(n.children[1]); typ=self.expr_type(n)
            needs_float=typ=='float' or (n.value in ('<','>','<=','>=','==','!=') and 'float' in (self.expr_type(n.children[0]),self.expr_type(n.children[1])))
            if needs_float:
                if self.expr_type(n.children[0])=='int': t=self.new_temp('float'); self.emit('itof',a,None,t); a=t
                if self.expr_type(n.children[1])=='int': t=self.new_temp('float'); self.emit('itof',b,None,t); b=t
            t=self.new_temp(typ); self.emit(n.value,a,b,t); return t
        
        if k=='Llamada':#evalua y combierte cada argumento segun param-type emite un cuadruplo  param por argumento
            args=[]
            expected=self.param_types.get(n.value, ())
            for i, arg_node in enumerate(n.children):
                value=self.expression(arg_node)
                if i < len(expected):
                    value=self.convert_value(value, self.expr_type(arg_node), expected[i])
                args.append(value)
            for a in args: self.emit('param',a)
            ret=self.return_types.get(n.value,'void'); t=self.new_temp(ret) if ret!='void' else None
            self.emit('call',n.value,str(len(args)),t); return t
        raise NotImplementedError('Expresión AST no implementada: '+k)

def ast_function(ast,name):# localiza el nodo DECLFUNCION con un nombre dado usado para validar main,numea cada 
    #cuadruplo con tres digitos (000)
    for n in ast.children:
        if n.kind=='DeclFuncion' and n.value==name: return n
    return None

def format_quads(code): return '\n'.join(f'{i:03}: {q}' for i,q in enumerate(code))
