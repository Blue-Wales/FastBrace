"""Positive and negative AST tests for check_layer_style.py."""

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
    """Create item."""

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
    assert not codes(VALID.replace('"Create item."', '"Create # item."'))


def test_parameter_and_return_contract_errors():
    assert "FB001" in codes(VALID.replace("request: RequestModel", "request_data: RequestModel"))
    assert "FB001" in codes(VALID.replace("db: Annotated[Session, Depends(get_db)]", "db: Session"))
    assert "FB002" in codes(VALID.replace("content=result", "content={}"))
    assert "FB002" in codes(VALID.replace("return JSONResponse(status_code=HTTP_200_OK, content=result)", "return result"))


def test_path_params_and_health_probe_protocol():
    """Verify REST path params and health probe exemption."""
    path_route = '''from fastapi import APIRouter, Depends
from starlette.responses import JSONResponse
from starlette.status import HTTP_200_OK
router = APIRouter()


@router.get("/items/{item_id}")
async def get_item(item_id: int, db: Session = Depends(get_db)):
    """Get item by ID."""

    result = await app.get(item_id=item_id)

    return JSONResponse(status_code=HTTP_200_OK, content=result)
'''
    assert not codes(path_route)
    assert "FB001" in codes(path_route.replace("/items/{item_id}", "/items"))

    health_route = '''from fastapi import APIRouter
router = APIRouter()


@router.get("/health/live")
async def liveness():
    """Liveness probe."""

    return {"status": "alive"}
'''
    assert not codes(health_route)


def test_cross_layer_import_direction_guardrails():
    """Verify FB010-FB012 cross-layer import checks."""
    domain_issues = CHECKER.check_layer_imports(
        "from api.user import user_router\n"
        "from application.user_app import UserAppService\n"
        "from sqlalchemy import select\n"
        "from infrastructure.models.user import User\n",
        Path("domain/service/user_service.py"),
    )
    assert len(domain_issues) == 4
    assert {code for _, code, _ in domain_issues} == {"FB010"}

    domain_repo_impl_ok = CHECKER.check_layer_imports(
        "from sqlalchemy import select\nfrom infrastructure.models.user import User\n",
        Path("domain/repo/user_repo.py"),
    )
    assert not domain_repo_impl_ok

    app_bad = CHECKER.check_layer_imports(
        "from api.user import user_router\n"
        "from api.request_body.user_request import CreateUserRequest\n"
        "from entrance.api_server import start_api_server\n",
        Path("application/user_app.py"),
    )
    assert len(app_bad) == 3
    assert {code for _, code, _ in app_bad} == {"FB011"}

    infra_bad = CHECKER.check_layer_imports(
        "from application.user_app import UserAppService\n",
        Path("infrastructure/utils/helper.py"),
    )
    assert {code for _, code, _ in infra_bad} == {"FB012"}

    infra_router_ok = CHECKER.check_layer_imports(
        "from api.user import user_router\n",
        Path("infrastructure/core/routers.py"),
    )
    assert not infra_router_ok


def test_docstrings_comments_and_spacing():
    assert "FB003" in codes(VALID.replace('    """Create item."""\n\n', ""))
    assert "FB004" in codes(VALID.replace("    result =", "    # Action\n    result ="))
    assert "FB005" in codes(VALID.replace("\n\n    result =", "\n    result ="))
    assert not codes(VALID.replace('"item", db=db', '"#item", db=db'))


def test_interface_contract_presence_and_private_helpers():
    source = '''class Repo:
    """Repository contract."""
    def get(self):
        """Fetch record."""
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
    """Another endpoint."""

    result = await app.get()

    return JSONResponse(status_code=HTTP_200_OK, content=result)
'''
    assert not codes(VALID.rstrip() + second)
    assert "FB005" in codes(VALID.rstrip() + second[1:])
