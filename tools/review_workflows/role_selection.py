"""Offline Harness choice for one scoped task. Only a trusted caller can attach readback."""

from scripts.release_archive_guard import require


ROLE_MINIMUM = {"planner": "DEEP", "implementer": "STANDARD", "reviewer": "STANDARD"}
RISK_MINIMUM = {"routine": "STANDARD", "math": "DEEP", "release": "DEEP", "sensitive-state": "DEEP"}


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip()


def _options(mapping, provider, role, profile):
    try:
        rows = mapping[provider][role][profile]
    except (KeyError, TypeError):
        raise ValueError(f"missing mapping for {provider}/{role}/{profile}") from None
    require(isinstance(rows, list) and rows, "empty model/effort mapping")
    order = mapping[provider].get("effort_order")
    require(isinstance(order, list) and all(map(_text, order)) and len(order) == len(set(order)),
            f"invalid effort order for {provider}")
    choices = {}
    for row in rows:
        require(isinstance(row, list) and len(row) == 2 and all(map(_text, row)),
                "expected a [model, effort] mapping")
        model, effort = row
        require(effort in order, f"unranked effort {effort} for {provider}")
        require(effort not in choices, f"ambiguous mapping for effort {effort}")
        choices[effort] = model
    require(list(choices) == sorted(choices, key=order.index), "mapping permits a lower effort override")
    return choices


def _require_supported(capabilities, provider, profile, model, effort):
    try:
        supported = capabilities[provider][profile][model]
    except (KeyError, TypeError):
        raise ValueError(f"missing capability for {provider}/{profile}/{model}") from None
    require(isinstance(supported, list) and all(map(_text, supported)) and effort in supported,
            f"unsupported effort {effort} for {provider}/{profile}/{model}")


def select_role(task, provider, mapping, capabilities, *, read_verified=None):
    """The optional trusted reader resolves a unique task attempt, role and instance.

    It authenticates invocation metadata outside this selector, returns None when
    unobserved, and raises ValueError on ambiguous evidence. The CLI has no reader.
    """
    result = dict(action="HOLD", selected=None, actual=None)
    try:
        require(isinstance(task, dict), "expected a task object")
        kind = task.get("kind")
        if kind == "mechanical":
            return dict(action="SCRIPT", selected=None, actual=None)
        require(kind == "judgment", "unknown task classification")
        task_id, role, instance = (task.get(k) for k in ("task", "role", "instance"))
        require(_text(task_id) and _text(instance), "missing scoped task or role instance")
        require(role in ROLE_MINIMUM, "unknown task role")
        if role == "reviewer":
            author = task.get("author_instance")
            require(_text(author) and author != instance, "independent reviewer instance required")
        risk = task.get("risk")
        require(risk in RISK_MINIMUM, "unknown task risk")
        minimum = "DEEP" if "DEEP" in (ROLE_MINIMUM[role], RISK_MINIMUM[risk]) else "STANDARD"
        profile = minimum
        override = task.get("override", {})
        if "override" in task:
            require(isinstance(override, dict) and override.get("task") == task_id
                    and override.get("role") == role, "override task or role mismatch")
            require(override.keys() <= {"task", "role", "profile", "effort"}
                    and ("profile" in override or "effort" in override), "unknown or empty override")
            profile = override.get("profile", minimum)
            require(profile in ("STANDARD", "DEEP"), "unknown override profile")
            require(minimum != "DEEP" or profile == minimum, "override below minimum DEEP")
        result.update(role=role, profile=profile)
        require(_text(provider), "choose a provider for a judgment task")
        choices = _options(mapping, provider, role, profile)
        effort = override.get("effort", next(iter(choices)))
        require(_text(effort) and effort in choices, f"effort outside mapping for {role}/{profile}")
        model = choices[effort]
        _require_supported(capabilities, provider, profile, model, effort)
        if profile != minimum or model != next(iter(choices.values())):
            baseline = choices if profile == minimum else _options(mapping, provider, role, minimum)
            base_effort, base_model = next(iter(baseline.items()))
            _require_supported(capabilities, provider, minimum, base_model, base_effort)
            if model != base_model:
                families = mapping[provider].get("effort_family", {})
                require(isinstance(families, dict) and _text(families.get(model))
                        and families[model] == families.get(base_model),
                        "override requires comparable model efforts")
            order = mapping[provider]["effort_order"]
            require(order.index(effort) >= order.index(base_effort),
                    f"profile override below baseline effort {base_effort}")
        selected = dict(provider=provider, model=model, effort=effort)
        result["selected"] = selected
        if read_verified is not None:
            scope = dict(task=task_id, role=role, instance=instance)
            observed = read_verified(task_id, role, instance)
            if observed is not None:
                require(isinstance(observed, dict) and all(observed.get(k) == v for k, v in scope.items()),
                        "invocation readback belongs to another task, role or instance")
                fields = ("invocation_id", "provider", "model", "effort")
                require(all(_text(observed.get(k)) for k in fields), "incomplete invocation readback")
                result["actual"] = {k: observed[k] for k in fields}
                require(all(observed[k] == v for k, v in selected.items()),
                        "observed invocation differs from selection")
        result["action"] = "SELECTED"
    except (ValueError, TypeError, OSError) as exc:
        result["reason"] = str(exc)
    return result
