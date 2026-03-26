def deserialize_value(raw_value, flag_type: str):
    if flag_type == "bool":
        if isinstance(raw_value, bool):
            return raw_value
        if isinstance(raw_value, str):
            normalized = raw_value.strip().lower()
            if normalized in {"true", "1"}:
                return True
            if normalized in {"false", "0"}:
                return False
        return raw_value
    if flag_type == "number":
        if isinstance(raw_value, (int, float)):
            return raw_value
        if isinstance(raw_value, str):
            normalized = raw_value.strip().replace(",", ".")
            try:
                if "." in normalized:
                    return float(normalized)
                return int(normalized)
            except ValueError:
                return raw_value
        return raw_value
    return raw_value