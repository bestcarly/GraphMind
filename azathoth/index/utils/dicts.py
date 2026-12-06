"""
Copyright (c) 2025 yanguangshun. All rights reserved.

本模块提供字典类型检查和验证的工具函数, 包括键值类型验证和类型转换功能.

作者: yanguangshun AI助手:柳诗言
最后修改时间: 2025-12-19
"""


def dict_has_keys_with_types(
    data: dict, expected_fields: list[tuple[str, type]], inplace: bool = False
) -> bool:
    """
    检查字典是否包含指定的键和对应的类型.
    
    该函数提供了字典结构验证功能:
    1. 检查字典是否包含所有必需的键;
    2. 验证每个键对应的值是否可以转换为指定类型;
    3. 支持就地类型转换(可选);
    4. 返回布尔值表示验证结果.
    
    参数:
        data (dict): 要验证的字典对象.
        expected_fields (list[tuple[str, type]]): 期望的字段列表, 每个元素为(字段名, 类型)的元组.
        inplace (bool): 是否就地转换类型, 默认为False.
            - True: 验证成功时会将值转换为指定类型;
            - False: 只进行验证, 不修改原字典.
            
    返回:
        bool: 验证结果, True表示所有字段都存在且类型正确.
        
    
    异常处理:
        - 如果字段不存在, 返回False;
        - 如果类型转换失败, 返回False;
        - 不会抛出异常, 只返回验证结果.
    """
    for field, field_type in expected_fields:
        if field not in data:
            return False

        value = data[field]
        try:
            cast_value = field_type(value)
            if inplace:
                data[field] = cast_value
        except (TypeError, ValueError):
            return False
    return True
