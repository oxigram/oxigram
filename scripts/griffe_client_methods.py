"""Griffe extension: document `Client`'s methods as methods.

Each API method is a function in `oxigram/client/methods/`, attached to
`Client` by assignment (`send_message = send_message`). Griffe reads that as
an attribute with no signature or docstring. This turns each such assignment
into an alias of the function, so the API reference shows the method's real
signature, docstring and source.

Used by the release workflow's `griffe dump` (see RELEASING.md).
"""

from __future__ import annotations

from typing import Any

import griffe


class ClientMethods(griffe.Extension):
    def on_package(self, *, pkg: griffe.Module, **kwargs: Any) -> None:
        if pkg.name != "oxigram":
            return
        client = pkg["client.Client"]
        module = client.module
        for name, member in list(client.members.items()):
            if member.is_alias or not member.is_attribute:
                continue
            value = member.value
            if not isinstance(value, griffe.ExprName):
                continue
            # The right-hand name is the module-level import, which the class
            # scope shadows, so resolve it from the module.
            imported = module.members.get(value.name)
            if imported is None or not imported.is_alias:
                continue
            try:
                target = pkg.modules_collection[imported.target_path]
            except KeyError:
                continue
            if target.is_function:
                client.set_member(name, griffe.Alias(name, target, parent=client))
