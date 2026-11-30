"""Controls for the recovered V0.6.7 anatomical transaction."""

import bpy


PRIMARY = (
    ("volume", "Volume"),
    ("firmeza", "Firmeza"),
    ("projecao", "Projeção"),
    ("separacao", "Separação"),
    ("posicao", "Posição vertical"),
    ("distribuicao", "Distribuição"),
)
COMPLEMENTARY = (
    ("largura_toracica", "Largura torácica"),
    ("circunferencia_busto", "Circunferência do busto"),
    ("circunferencia_inframamaria", "Circunferência inframamária"),
    ("contorno_peitoral", "Contorno peitoral"),
    ("projecao_mamilos", "Projeção dos mamilos"),
    ("dimensao_mamilos", "Dimensão dos mamilos"),
)
FIELDS = PRIMARY + COMPLEMENTARY
DEFAULTS = {field: 0.5 if field in {"volume", "firmeza"} else 0.0 for field, _ in FIELDS}
ASYMMETRY = (
    ("volume", "Volume"), ("projecao", "Projeção"), ("largura", "Largura"),
    ("caimento", "Caimento"), ("posicao", "Posição vertical"), ("intensidade", "Intensidade"),
)
ASYMMETRY_DEFAULTS = {name: float(name == "intensidade") for name, _ in ASYMMETRY}
_runtime = None


def bind(transaction, key_for_context, hide_preview, asymmetry):
    global _runtime
    _runtime = (transaction, key_for_context, hide_preview, asymmetry)


class FUGA_V067_PG_Breasts(bpy.types.PropertyGroup):
    __annotations__ = {
        field: bpy.props.FloatProperty(
            name=label, default=DEFAULTS[field], min=0.0 if DEFAULTS[field] else -1.0,
            max=1.0, precision=3,
        )
        for field, label in FIELDS
    }
    __annotations__.update({
        "assimetria_" + field: bpy.props.FloatProperty(
            name=label, default=ASYMMETRY_DEFAULTS[field], min=0.0 if field == "intensidade" else -1.0,
            max=1.0, precision=3,
        )
        for field, label in ASYMMETRY
    })


class FUGA_V067_OT_Breasts(bpy.types.Operator):
    bl_idname = "fuga.apply_breast_anatomy_v067"
    bl_label = "Aplicar anatomia mamária"
    bl_options = {"REGISTER", "UNDO"}
    neutral: bpy.props.BoolProperty()
    asymmetry: bpy.props.BoolProperty()

    @classmethod
    def poll(cls, context):
        if _runtime is None or _runtime[1](context) is None:
            cls.poll_message_set("Abra a cena pelo inicializador FUGA V0.6.7")
            return False
        if context.mode != "OBJECT":
            cls.poll_message_set("Use o Modo Objeto")
            return False
        return True

    def execute(self, context):
        transaction, key_for_context, hide_preview, apply_asymmetry = _runtime
        key = key_for_context(context)
        settings = context.scene.fuga_v067_breasts
        defaults = ASYMMETRY_DEFAULTS if self.asymmetry else DEFAULTS
        prefix = "assimetria_" if self.asymmetry else ""
        values = defaults if self.neutral else {name: getattr(settings, prefix + name) for name in defaults}
        previous = key.value
        try:
            key.value = 0.0
            context.view_layer.update()
            if self.asymmetry:
                result = apply_asymmetry(confirmar=True, **values)
                if not result["confirmada"] or result["status"] != "COMMIT":
                    raise RuntimeError(f"Assimetria não aplicada ({result['status']})")
            else:
                result = transaction(**values)
                if not result["confirmada"] or result["diagnostico"]["status"] != "VALIDADA":
                    raise RuntimeError("A configuração não passou na validação geométrica")
        except Exception as exc:
            key.value = previous
            context.view_layer.update()
            messages = {
                "ALERTA_GEOMETRICO_BLOQUEADO": "A configuração excede os limites do motor. Reduza os controles.",
                "REVISAO_GEOMETRICA_OBRIGATORIA": "A geometria exige revisão. O estado anterior foi restaurado.",
            }
            self.report({"ERROR"}, messages.get(str(exc), str(exc) or type(exc).__name__))
            return {"CANCELLED"}
        if self.neutral:
            for name, value in defaults.items():
                setattr(settings, prefix + name, value)
        hide_preview(False)
        self.report({"INFO"}, "Assimetria validada e aplicada" if self.asymmetry else
                    "Anatomia mamária validada e aplicada ao laboratório")
        return {"FINISHED"}


class FUGA_V067_PT_Breasts(bpy.types.Panel):
    bl_label = "Anatomia mamária · V0.6.7"
    bl_idname = "FUGA_V067_PT_breast_anatomy"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "FUGA"
    bl_order = -10

    def draw(self, context):
        layout = self.layout
        settings = context.scene.fuga_v067_breasts
        for title, fields in (("Forma", PRIMARY), ("Tórax e detalhes", COMPLEMENTARY)):
            box = layout.box()
            box.label(text=title)
            for name, _ in fields:
                box.prop(settings, name, slider=True)
        layout.operator(FUGA_V067_OT_Breasts.bl_idname)
        layout.operator(FUGA_V067_OT_Breasts.bl_idname, text="Restaurar anatomia neutra").neutral = True


class FUGA_V067_PT_BreastAsymmetry(bpy.types.Panel):
    bl_label = "Assimetria"
    bl_idname = "FUGA_V067_PT_breast_asymmetry"
    bl_parent_id = FUGA_V067_PT_Breasts.bl_idname
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        settings = context.scene.fuga_v067_breasts
        for name, _ in ASYMMETRY:
            self.layout.prop(settings, "assimetria_" + name, slider=True)
        self.layout.operator(FUGA_V067_OT_Breasts.bl_idname, text="Aplicar assimetria").asymmetry = True
        reset = self.layout.operator(FUGA_V067_OT_Breasts.bl_idname, text="Restaurar simetria")
        reset.asymmetry = reset.neutral = True


CLASSES = (FUGA_V067_PG_Breasts, FUGA_V067_OT_Breasts, FUGA_V067_PT_Breasts,
           FUGA_V067_PT_BreastAsymmetry)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.fuga_v067_breasts = bpy.props.PointerProperty(type=FUGA_V067_PG_Breasts)


def unregister():
    global _runtime
    _runtime = None
    del bpy.types.Scene.fuga_v067_breasts
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
