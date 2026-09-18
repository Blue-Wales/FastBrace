"""静态规范检查器的正反用例，不启动应用或连接数据库。"""

import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "check_layer_style", Path(__file__).resolve().parents[2] / "scripts/check_layer_style.py"
)
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)

VALID = '''from fastapi import APIRouter, Depends
from typing import Annotated
from starlette.responses import JSONResponse
from starlette.status import HTTP_200_OK
router = APIRouter()


@router.post("/item")
async def create(request: RequestModel, db: Annotated[Session, Depends(get_db)]):
    """创建条目。"""

    app = factory.get_bean("item", db=db)

    result = await app.create(
        request=request,
    )

    return JSONResponse(status_code=HTTP_200_OK, content=result)
'''


def codes(source):
    return {code for _, code, _ in CHECKER.check_source(source)}


def test_valid_multiline_route_and_dependency_forms():
    assert not codes(VALID)
    assert not codes(VALID.replace("db: Annotated[Session, Depends(get_db)]", "db: Session = Depends(get_db)"))
    assert not codes(VALID.replace("JSONResponse", "Json").replace("import Json", "import JSONResponse as Json"))
    assert not codes(VALID.replace('"创建条目。"', '"创建 # 条目。"'))


def test_parameter_and_return_contract_errors():
    assert "FB001" in codes(VALID.replace("request: RequestModel", "request_data: RequestModel"))
    assert "FB001" in codes(VALID.replace("db: Annotated[Session, Depends(get_db)]", "db: Session"))
    assert "FB002" in codes(VALID.replace("content=result", "content={}"))
    assert "FB002" in codes(VALID.replace("return JSONResponse(status_code=HTTP_200_OK, content=result)", "return result"))


def test_docstrings_comments_and_spacing():
    assert "FB003" in codes(VALID.replace('    """创建条目。"""\n\n', ""))
    assert "FB004" in codes(VALID.replace("    result =", "    # 操作\n    result ="))
    assert "FB005" in codes(VALID.replace("\n\n    result =", "\n    result ="))
    assert not codes(VALID.replace('"item", db=db', '"#item", db=db'))


def test_interface_contract_presence_and_private_helpers():
    source = '''class Repo:
    """仓储职责。"""
    def get(self):
        """获取记录；参数：无；返回：记录；异常：不存在。"""
    def _helper(self):
        pass
'''
    assert not CHECKER.check_source(source, route_file=False)
    assert CHECKER.check_source("class Repo:\n    def get(self): pass", route_file=False)


def test_helper_functions_are_not_routes_and_syntax_errors_are_reported():
    assert not codes("def helper(data):\n    return data\n")
    assert codes("def invalid(") == {"FB000"}


def test_decorated_routes_keep_two_blank_lines():
    second = '''\n\n\n@router.get("/other")
async def other():
    """另一个接口。"""

    result = await app.get()

    return JSONResponse(status_code=HTTP_200_OK, content=result)
'''
    assert not codes(VALID.rstrip() + second)
    assert "FB005" in codes(VALID.rstrip() + second[1:])
