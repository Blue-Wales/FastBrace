#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : response_model_generator.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

from typing import TypeVar

from pydantic import BaseModel, Field, create_model

T = TypeVar("T")


class ResponseModelFactory:
    """Factory for creating standardized API response models."""

    @classmethod
    def create_response_model(
        cls,
        data_class: type,
        name: str | None = None,
        code_default: int = 200,
        message_default: str = "success",
        code_description: str = "状态码",
        message_description: str = "状态信息",
        data_description: str = "返回数据",
    ) -> type[BaseModel]:
        """Create a standardized response model class.

        Args:
            data_class: Payload data type.
            name: Response model class name; auto-generated from data_class if None.
            code_default: Default status code.
            message_default: Default status message.
            code_description: Description for the code field.
            message_description: Description for the message field.
            data_description: Description for the data field.

        Returns:
            Dynamically created Pydantic response model class.
        """
        # Auto-generate model name from data_class if not provided
        if name is None:
            data_class_name = getattr(data_class, "__name__", str(data_class))
            name = f"{data_class_name}ResponseModel"

        # Build the model dynamically with Pydantic's create_model
        return create_model(
            name,
            code=(int, Field(default=code_default, description=code_description)),
            message=(str, Field(default=message_default, description=message_description)),
            data=(data_class, Field(description=data_description)),
            __doc__=f"动态生成的响应模型，数据类型: {data_class}",
        )


# Convenience helper function
def generate_response_model(
    data_class: type,
    name: str | None = None,
    code_default: int = 200,
    message_default: str = "success",
) -> type[BaseModel]:
    """Generate a standardized response model.

    Args:
        data_class: Payload data type.
        name: Response model class name; auto-generated from data_class if None.
        code_default: Default status code.
        message_default: Default status message.

    Returns:
        Generated Pydantic response model class.
    """
    return ResponseModelFactory.create_response_model(
        data_class=data_class, name=name, code_default=code_default, message_default=message_default
    )


class PagedResponseModelFactory(ResponseModelFactory):
    """Factory for creating paginated response models."""

    @classmethod
    def create_paged_response_model(
        cls,
        item_class: type,
        name: str | None = None,
        code_default: int = 200,
        message_default: str = "success",
    ) -> type[BaseModel]:
        """Create a paginated response model.

        Args:
            item_class: Type of each item in the page.
            name: Response model class name.
            code_default: Default status code.
            message_default: Default status message.

        Returns:
            Generated paginated response model class.
        """
        # Build the paginated data model name
        page_data_name = f"{getattr(item_class, '__name__', 'Item')}PagedData"

        # Create the paginated data model
        paged_data_class = create_model(
            page_data_name,
            total=(int, Field(default=0, description="总记录数")),
            page=(int, Field(default=1, description="当前页码")),
            page_size=(int, Field(default=10, description="每页记录数", gt=0)),
            items=(list[item_class], Field(default_factory=list, description="记录列表")),
            pages=(int, Field(default=0, description="总页数")),
        )

        # Wrap paged data in the standard response envelope
        return cls.create_response_model(
            data_class=paged_data_class,
            name=name or f"{getattr(item_class, '__name__', 'Item')}PagedResponseModel",
            code_default=code_default,
            message_default=message_default,
        )


# Convenience helper for paginated response models
def generate_paged_response_model(
    item_class: type,
    name: str | None = None,
    code_default: int = 200,
    message_default: str = "success",
) -> type[BaseModel]:
    """Generate a paginated response model.

    Args:
        item_class: Type of each item in the page.
        name: Response model class name.
        code_default: Default status code.
        message_default: Default status message.

    Returns:
        Generated paginated response model class.
    """
    return PagedResponseModelFactory.create_paged_response_model(
        item_class=item_class, name=name, code_default=code_default, message_default=message_default
    )


# Factory for list response models
class ListResponseModelFactory(ResponseModelFactory):
    """Factory for creating list response models."""

    @classmethod
    def create_list_response_model(
        cls,
        item_class: type,
        name: str | None = None,
        code_default: int = 200,
        message_default: str = "success",
        data_description: str = "返回数据列表",
    ) -> type[BaseModel]:
        """Create a list response model.

        Args:
            item_class: Type of each item in the list.
            name: Model class name; auto-generated if None.
            code_default: Default status code.
            message_default: Default status message.
            data_description: Description for the data field.

        Returns:
            Generated list response model class.
        """
        # Auto-generate model name
        if name is None:
            item_name = getattr(item_class, "__name__", str(item_class))
            name = f"{item_name}ListResponseModel"

        # Create list payload data model
        list_data_class = create_model(
            f"{name}Data",
            items=(list[item_class], Field(default_factory=list, description="数据列表")),
        )

        # Wrap list payload in the standard response envelope
        return super().create_response_model(
            data_class=list_data_class,
            name=name,
            code_default=code_default,
            message_default=message_default,
            data_description=data_description,
        )


def generate_list_response_model(
    item_class: type,
    name: str | None = None,
    code_default: int = 200,
    message_default: str = "success",
    data_description: str = "返回数据列表",
) -> type[BaseModel]:
    """Generate a list response model.

    Args:
        item_class: Type of each item in the list.
        name: Model class name; auto-generated if None.
        code_default: Default status code.
        message_default: Default status message.
        data_description: Description for the data field.

    Returns:
        Generated list response model class.
    """
    return ListResponseModelFactory.create_list_response_model(
        item_class=item_class,
        name=name,
        code_default=code_default,
        message_default=message_default,
        data_description=data_description,
    )
