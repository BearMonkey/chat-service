


from pathlib import Path

from jinja2 import Environment, FileSystemLoader, TemplateNotFound


# 获取模板的路径 Path(__file__)是当前文件的所在路径 services/prompt.py 所以第一个parent就是 services/
TEMPLATE_DIR = Path(__file__).parent.parent / "prompts"

env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))

def render_prompt(template_name: str, **kwargs) -> str:
    """
    加载 Prompt 模板并渲染
    用法: render_prompt("assistant.j2", name="小智", stylassistant.j2e="简洁")
    """
    try:
        template = env.get_template(template_name)
        return template.render(**kwargs)
    except TemplateNotFound:
        raise FileNotFoundError(f"模版文件不存在：{template_name}")