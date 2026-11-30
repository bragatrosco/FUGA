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


def displayed_coordinates(obj, context):
    import numpy as np

    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        coords = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
        mesh.vertices.foreach_get("co", coords)
        return coords.reshape(-1, 3)
    finally:
        evaluated.to_mesh_clear()


def bind(transaction, key_for_context, hide_preview, asymmetry):
    global _runtime
    _runtime = (transaction, key_for_context, hide_preview, asymmetry)


def matches_topology(obj, reference):
    import numpy as np

    if (obj.type != "MESH" or obj.data.users != 1 or obj.data.shape_keys is None
            or not obj.data.shape_keys.use_relative
            or len(obj.data.vertices) != len(reference.data.vertices)
            or len(obj.data.edges) != len(reference.data.edges)):
        return False
    edges = np.empty(len(obj.data.edges) * 2, dtype=np.int32)
    expected = np.empty_like(edges)
    obj.data.edges.foreach_get("vertices", edges)
    reference.data.edges.foreach_get("vertices", expected)
    return np.array_equal(edges, expected)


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
    bl_options = {"UNDO"}
    neutral: bpy.props.BoolProperty(options={"HIDDEN", "SKIP_SAVE"})
    asymmetry: bpy.props.BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        if _runtime is None or _runtime[1](context) is None:
            cls.poll_message_set("Abra a cena pelo inicializador FUGA V0.6.7")
            return False
        if context.mode != "OBJECT":
            cls.poll_message_set("Use o Modo Objeto")
            return False
        target = context.active_object
        if target is None or target.type != "MESH" or not target.visible_get(view_layer=context.view_layer):
            cls.poll_message_set("Selecione a malha visível de um personagem")
            return False
        return True

    def execute(self, context):
        import numpy as np

        transaction, key_for_context, hide_preview, apply_asymmetry = _runtime
        key = key_for_context(context)
        lab = context.view_layer.objects["FUGA_Human_Laboratorio_V067"]
        target = context.active_object
        if not matches_topology(target, lab):
            self.report({"ERROR"}, "Malha incompatível. Os controles requerem a topologia MPFB do FUGA.")
            return {"CANCELLED"}
        settings = context.scene.fuga_v067_breasts
        defaults = ASYMMETRY_DEFAULTS if self.asymmetry else DEFAULTS
        prefix = "assimetria_" if self.asymmetry else ""
        values = defaults if self.neutral else {name: getattr(settings, prefix + name) for name in defaults}
        preview_key = key if target == lab else None
        previous = preview_key.value if preview_key is not None else None
        try:
            before = displayed_coordinates(target, context)
            if preview_key is not None:
                preview_key.value = 0.0
            context.view_layer.update()
            if self.asymmetry:
                result = apply_asymmetry(target, confirmar=True, **values)
                if not result["confirmada"] or result["status"] != "COMMIT":
                    raise RuntimeError(f"Assimetria não aplicada ({result['status']})")
            else:
                result = transaction(target, **values)
                if not result["confirmada"] or result["diagnostico"]["status"] != "VALIDADA":
                    raise RuntimeError("A configuração não passou na validação geométrica")
        except Exception as exc:
            if preview_key is not None:
                preview_key.value = previous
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
        context.view_layer.update()
        after = displayed_coordinates(target, context)
        if before.shape != after.shape:
            self.report({"INFO"}, f"{target.name}: malha visível atualizada")
        else:
            displacement = np.linalg.norm(after - before, axis=1)
            changed = int(np.count_nonzero(displacement > 1e-6))
            if changed:
                maximum = float(displacement.max()) * 1000.0
                self.report({"INFO"}, f"{target.name}: {changed} vértices visíveis alterados (máx. {maximum:.2f} mm)")
            else:
                self.report({"INFO"}, f"{target.name}: nenhuma mudança visível para estes valores")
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
        target = context.active_object
        layout.label(text=f"Alvo: {target.name}" if target else "Selecione um personagem", icon="MESH_DATA")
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
