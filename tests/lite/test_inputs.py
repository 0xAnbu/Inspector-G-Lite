import pytest
from fastapi import HTTPException

from inspector_g.lite.inputs import valid_input


@pytest.mark.parametrize(('kind','scope','value','context','expected'), [
    ('alias','people','  Usuario_01  ',None,'Usuario_01'),
    ('name','people','Ángel de Paz',None,'Ángel de Paz'),
    ('email','companies','Info+Audit@EJEMPLO.test',None,'Info+Audit@ejemplo.test'),
    ('phone','people','+1 202 555 0123',None,'+12025550123'),
    ('phone','people','912 345 678','ES','912345678'),
    ('domain','companies','Ejemplo.test',None,'ejemplo.test'),
    ('file','people','0'*32,None,'0'*32),
    ('image','companies','a'*32,None,'a'*32),
    ('company_name','companies','Alfa S. L.','ES','Alfa S. L.'),
    ('ip','companies','2001:0db8::1',None,'2001:db8::1'),
    ('company_registry','companies','Hoja 123','ES','Hoja 123'),
    ('url','companies','https://ejemplo.test/a?x=1#b',None,'https://ejemplo.test/a?x=1#b'),
    ('location','people','40.4,-3.7',None,'40.4,-3.7'),
])
def test_approved_inputs_are_conservative(kind,scope,value,context,expected):
    assert valid_input(kind,scope,value,context) == expected


@pytest.mark.parametrize(('kind','scope','value','context'), [
    ('alias','companies','usuario',None), ('name','people',' ',None),
    ('email','people','sin-dominio@',None), ('phone','people','912 345 678',None),
    ('domain','companies','https://ejemplo.test/',None), ('file','people','/tmp/file',None),
    ('image','people','../foto.png',None), ('company_name','people','Alfa','ES'),
    ('ip','companies','256.0.0.1',None), ('company_registry','companies','hoja',None),
    ('url','companies','javascript:alert(1)',None), ('location','companies','90.1,-3.7',None),
])
def test_invalid_or_incompatible_inputs(kind,scope,value,context):
    with pytest.raises(HTTPException) as exc:
        valid_input(kind,scope,value,context)
    assert exc.value.status_code == 422
