#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Project : FastBrace
@File    : oop_utils.py
@Author  : Blue-Wales
@Date    : 2026-08-22
"""

import sys
from abc import ABC, ABCMeta, abstractmethod
from collections.abc import Callable
from typing import Any


def import_class(module_path: str, class_name: str | None = None) -> Any:
    """Import a class by dotted path (e.g. "a.b.c").

    Returns None if the target module or class does not exist.

    :param module_path: Dotted module path, e.g. "a.b.c"
    :param class_name: Class name; if None, uses the last segment of module_path
    :return: Imported class or None
    """
    try:
        __import__(module_path)
    except ImportError:
        return None

    if not class_name:
        class_name = module_path.split(".")[-1]

    try:
        a_module = sys.modules[module_path]
        a_class = getattr(a_module, class_name)
    except (KeyError, AttributeError):
        return None

    return a_class


class NeedImplemented:
    """Sentinel for class attributes that subclasses must override.

    Used together with ClsAttrCheckMixin; raises NotImplementedError if a
    concrete subclass does not override the marked attribute.

    Example:
        class Base(ABC, ClsAttrCheckMixin):
            attr1 = NeedImplemented()

        class A(Base):
            attr1 = 'A'
    """


class ClsAttrCheckMixin:
    """Mixin that verifies subclasses override required class attributes.

    Note: Abstract/base classes must be named with a "Base" prefix. Any
    subclass whose name does not start with "Base" is checked for attributes
    still set to NeedImplemented, raising NotImplementedError if found.
    """

    def __init_subclass__(cls, **kwargs):
        if cls.__name__.startswith("Base"):
            return

        for name in dir(cls):
            try:
                attr = getattr(cls, name)
            except AttributeError:
                continue

            if isinstance(attr, NeedImplemented):
                raise NotImplementedError(f"The attribute {name} need to be implemented!")


class Factory:
    """Class registry factory."""

    def __init__(self):
        self.cls_map = {}

    def has(self, cls_name: Any) -> bool:
        return cls_name in self.cls_map

    def get_class(self, cls_name: Any) -> Any:
        if cls_name not in self.cls_map:
            return None

        return self.cls_map[cls_name]

    def get_instance(self, cls_name: Any, *args, **kwargs) -> Any:
        cls = self.get_class(cls_name)
        if not cls:
            return None

        return cls(*args, **kwargs)

    def register(self, cls_name: Any, cls: str | Any) -> None:
        """Register a class under cls_name.

        :param cls_name: Registration key
        :param cls: Either the class object directly or a dotted import path (e.g. "a.b.ClassB")
        """
        if isinstance(cls, str):
            cls = import_class(cls)

        self.cls_map[cls_name] = cls

    def __call__(self, cls_name, *args, **kwargs):
        return self.get_instance(cls_name, *args, **kwargs)


def build_fac(identifier: str, *base_classes: type) -> Callable:
    """Build a Factory populated with all direct subclasses of the given base classes.

    Note: All subclasses must be imported before calling this function so they
    can be discovered via ``__subclasses__()``.

    :param identifier: Class attribute name used as the registration key, e.g.:
        class A:
            __id__ = ''

        class B(A):
            __id__ = 'class B'

        class C(A):
            __id__ = 'class C'

        fac = build_fac('__id__', A)
        b = fac('class B')
        b_cls = fac.get_class('class B')
    :param base_classes: Base classes whose subclasses will be registered
    :return: Populated Factory instance
    """
    subclasses = []
    for parent_cls in base_classes:
        subclasses.extend(parent_cls.__subclasses__())

    fac = Factory()
    for sub_cls in subclasses:
        fac.register(getattr(sub_cls, identifier), sub_cls)

    return fac


class Publisher:
    def __init__(self, *args, **kwargs):
        self._observers = []

    def add_observer(self, observer):
        if observer in self._observers:
            return

        self._observers.append(observer)

    def remove_observer(self, observer):
        try:
            self._observers.remove(observer)
        except ValueError:
            return

    def notify(self, channel: str, **kwargs):
        for obs in self._observers:
            if channel not in obs.channels:
                continue

            obs.action(self, channel, **kwargs)


class Observer(ABC):
    # Subclasses must override this tuple to declare subscribed channels
    channels = ()

    @abstractmethod
    def action(self, publisher, channel: str, **kwargs):
        pass


class DataDescriptor:
    def __init__(self, name):
        self.name = name

    def __get__(self, instance, owner):
        return instance.__dict__[self.name]

    def __set__(self, instance, value):
        instance.__dict__[self.name] = value


class SingletonMeta(type):
    """Singleton metaclass."""

    def __init__(cls, *args, **kwargs):
        cls.__instance = None
        super().__init__(*args, **kwargs)

    def __call__(cls, *args, **kwargs):
        if cls.__instance is None:
            cls.__instance = super().__call__(*args, **kwargs)
        return cls.__instance


class ABCSingletonMeta(ABCMeta):
    """Singleton metaclass."""

    def __init__(cls, *args, **kwargs):
        cls.__instance = None
        super().__init__(*args, **kwargs)

    def __call__(cls, *args, **kwargs):
        if cls.__instance is None:
            cls.__instance = super().__call__(*args, **kwargs)
        return cls.__instance
