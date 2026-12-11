"""Self-contained prompt and canvas presets for the Tela sheet workflow."""

from comfy_api.latest import io


STANDARD = "Standard 5 views"
ALL_VIEWS = "All 13 views"

_BASE = (
    "Create one character reference sheet from <Picture 1> on a plain white background. "
    "Each requested view appears once. Keep the character's identity, proportions, clothing, "
    "accessories and rendering style consistent. Preserve asymmetrical details without mirroring."
)
_FRONT_PORTRAIT = "Front-facing head and shoulders."
_RIGHT_PROFILE = "Strict profile of the head and shoulders, nose toward image-right."
_BODY = (
    "Three standing full-body views, equal in scale, with head and feet fully visible: "
    "front, strict profile with nose and toes toward image-right, and back, in that order."
)
_PRESETS = {
    STANDARD: (3840, 1536, (
        "Arrange five views side by side, from left to right.",
        _FRONT_PORTRAIT, _RIGHT_PROFILE, _BODY,
    )),
    ALL_VIEWS: (5152, 1344, (
        "Arrange four blocks side by side, from left to right.",
        "Block 1: six head-and-shoulders portraits in a two-column, three-row grid.",
        f"Top row: {_FRONT_PORTRAIT} {_RIGHT_PROFILE}",
        "Middle row: strict profile facing image-left, then a 45-degree three-quarter view facing image-right.",
        "Bottom row: a 45-degree three-quarter view facing image-left, then a direct rear portrait.",
        f"Block 2: {_BODY}",
        "Block 3: the same outfit laid flat without a person, front on the left and back on the right.",
        "Block 4: a close-up of both hands above a close-up of both feet. "
        "Retain the reference's gloves and footwear when present.",
    )),
}


def sheet_settings(views, additional_prompt=""):
    width, height, layout = _PRESETS[views]
    lines = [_BASE, *layout]
    additional_prompt = additional_prompt.strip()
    if additional_prompt:
        lines.append(f"Additional instructions: {additional_prompt}")
    return "\n".join(lines), width, height


class TelaSheetSettings(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="H3CharacterSheetTelaSettings",
            display_name="H3 Character Sheet Tela Settings",
            category="H3/Character Sheet",
            description="Choose a sheet layout and connect prompt, width and height to Tela Render. "
                        "Connect the character image directly to Tela Render.",
            inputs=[
                io.Combo.Input("views", options=list(_PRESETS), default=STANDARD, display_name="Views",
                               tooltip="Choose Standard 5 views (3840 × 1536) or All 13 views (5152 × 1344)."),
                io.String.Input("additional_prompt", default="", multiline=True, display_name="Additional prompt",
                                tooltip="Optional instructions added after the sheet layout."),
            ],
            outputs=[io.String.Output("prompt"), io.Int.Output("width"), io.Int.Output("height")],
        )

    @classmethod
    def execute(cls, views, additional_prompt=""):
        return io.NodeOutput(*sheet_settings(views, additional_prompt))
