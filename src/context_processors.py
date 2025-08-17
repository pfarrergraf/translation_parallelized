from src.config import APP_NAME


async def global_vars_processor(request):
    """
    Injects global variables into the context of all templates.
    """
    return {"APP_NAME": APP_NAME}
