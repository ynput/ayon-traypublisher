from ayon_server.settings import BaseSettingsModel, SettingsField

from .creator_plugins import ProductTypeItemModel


class SimpleCreatorPlugin(BaseSettingsModel):
    _layout = "expanded"
    product_base_type: str = SettingsField(
        "", title="Product base type"
    )
    identifier: str = SettingsField(
        "",
        title="Identifier",
        description="Product base type is used if not filled",
        placeholder="Use product base type name (Must be unique)",
    )
    label: str = SettingsField("", title="Label")
    icon: str = SettingsField("", title="Icon", widget="icon")
    default_variants: list[str] = SettingsField(
        default_factory=list,
        title="Default Variants"
    )
    description: str = SettingsField(
        "",
        title="Description",
        widget="textarea"
    )
    detailed_description: str = SettingsField(
        "",
        title="Detailed Description",
        widget="textarea"
    )
    allow_sequences: bool = SettingsField(
        False,
        title="Allow sequences"
    )
    allow_multiple_items: bool = SettingsField(
        False,
        title="Allow multiple items"
    )
    allow_version_control: bool = SettingsField(
        False,
        title="Allow version control"
    )
    extensions: list[str] = SettingsField(
        default_factory=list,
        title="Extensions"
    )
    product_type_items: list[ProductTypeItemModel] = SettingsField(
        default_factory=list,
        title="Product type items",
        description=(
            "Optional list of product types that this plugin can create."
        )
    )


DEFAULT_SIMPLE_CREATORS = [
    {
        "product_base_type": "workfile",
        "identifier": "",
        "product_type_items": [],
        "label": "Workfile",
        "icon": "home_repair_service",
        "default_variants": [
            "Main"
        ],
        "description": "Backup of a working scene",
        "detailed_description": "Workfiles are full scenes from any application that are directly edited by artists. They represent a state of work on a task at a given point and are usually not directly referenced into other scenes.",  # noqa: E501
        "allow_sequences": False,
        "allow_multiple_items": False,
        "allow_version_control": False,
        "extensions": [
            ".ma",
            ".mb",
            ".nk",
            ".hrox",
            ".hip",
            ".hiplc",
            ".hipnc",
            ".blend",
            ".scn",
            ".tvpp",
            ".comp",
            ".zip",
            ".prproj",
            ".drp",
            ".psd",
            ".psb",
            ".aep",
            ".spm",
        ]
    },
    {
        "product_base_type": "model",
        "identifier": "",
        "product_type_items": [],
        "label": "Model",
        "icon": "language",
        "default_variants": [
            "Main",
            "Proxy",
            "Sculpt"
        ],
        "description": "Clean models",
        "detailed_description": "Models should only contain geometry data, without any extras like cameras, locators or bones.\n\nKeep in mind that models published from tray publisher are not validated for correctness. ",  # noqa: E501
        "allow_sequences": False,
        "allow_multiple_items": True,
        "allow_version_control": False,
        "extensions": [
            ".ma",
            ".mb",
            ".obj",
            ".abc",
            ".fbx",
            ".bgeo",
            ".bgeogz",
            ".bgeosc",
            ".bgeo.gz",
            ".bgeo.sc",
            ".usd",
            ".blend"
        ]
    },
    {
        "product_base_type": "pointcache",
        "identifier": "",
        "product_type_items": [],
        "label": "Pointcache",
        "icon": "animation",
        "default_variants": [
            "Main"
        ],
        "description": "Geometry Caches",
        "detailed_description": "Alembic or bgeo cache of animated data",
        "allow_sequences": True,
        "allow_multiple_items": True,
        "allow_version_control": False,
        "extensions": [
            ".abc",
            ".bgeo",
            ".bgeogz",
            ".bgeosc",
            ".bgeo.gz",
            ".bgeo.sc"
        ]
    },
    {
        "product_base_type": "plate",
        "identifier": "",
        "product_type_items": [],
        "label": "Plate",
        "icon": "camera_roll",
        "default_variants": [
            "Main",
            "BG",
            "Animatic",
            "Reference",
            "Offline"
        ],
        "description": "Footage Plates",
        "detailed_description": "Any type of image sequence coming from outside of the studio. Usually camera footage, but could also be animatics used for reference.",  # noqa: E501
        "allow_sequences": True,
        "allow_multiple_items": True,
        "allow_version_control": False,
        "extensions": [
            ".exr",
            ".sxr",
            ".png",
            ".dng",
            ".dpx",
            ".jpg",
            ".jpeg",
            ".tiff",
            ".tif",
            ".mov",
            ".mp4",
            ".avi"
        ]
    },
    {
        "product_base_type": "render",
        "identifier": "",
        "product_type_items": [],
        "label": "Render",
        "icon": "photo_library",
        "default_variants": [],
        "description": "Rendered images or video",
        "detailed_description": "Sequence or single file renders",
        "allow_sequences": True,
        "allow_multiple_items": True,
        "allow_version_control": False,
        "extensions": [
            ".exr",
            ".sxr",
            ".png",
            ".dng",
            ".dpx",
            ".jpg",
            ".jpeg",
            ".tiff",
            ".tif",
            ".mov",
            ".mp4",
            ".avi"
        ]
    },
    {
        "product_base_type": "camera",
        "identifier": "",
        "product_type_items": [],
        "label": "Camera",
        "icon": "videocam",
        "default_variants": [],
        "description": "3d Camera",
        "detailed_description": "Ideally this should be only camera itself with baked animation, however, it can technically also include helper geometry.",  # noqa: E501
        "allow_sequences": False,
        "allow_multiple_items": True,
        "allow_version_control": False,
        "extensions": [
            ".abc",
            ".ma",
            ".hip",
            ".blend",
            ".fbx",
            ".usd"
        ]
    },
    {
        "product_base_type": "image",
        "identifier": "",
        "product_type_items": [],
        "label": "Image",
        "icon": "imagesmode",
        "default_variants": [
            "Reference",
            "Texture",
            "Concept",
            "Background"
        ],
        "description": "Single image",
        "detailed_description": "Any image data can be published as image product type. References, textures, concept art, matte paints. This is a fallback 2d product type for everything that doesn't fit more specific product type.",  # noqa: E501
        "allow_sequences": False,
        "allow_multiple_items": True,
        "allow_version_control": False,
        "extensions": [
            ".exr",
            ".sxr",
            ".jpg",
            ".jpeg",
            ".dng",
            ".dpx",
            ".bmp",
            ".tif",
            ".tiff",
            ".png",
            ".psb",
            ".psd"
        ]
    },
    {
        "product_base_type": "vdbcache",
        "identifier": "",
        "product_type_items": [],
        "label": "VDB Volumes",
        "icon": "local_fire_department",
        "default_variants": [],
        "description": "Sparse volumetric data",
        "detailed_description": "Hierarchical data structure for the efficient storage and manipulation of sparse volumetric data discretized on three-dimensional grids",  # noqa: E501
        "allow_sequences": True,
        "allow_multiple_items": True,
        "allow_version_control": False,
        "extensions": [
            ".vdb"
        ]
    },
    {
        "product_base_type": "matchmove",
        "identifier": "",
        "product_type_items": [],
        "label": "Matchmove",
        "icon": "switch_video",
        "default_variants": [
            "Camera",
            "Object",
            "Mocap"
        ],
        "description": "Matchmoving script",
        "detailed_description": "Script exported from matchmoving application to be later processed into a tracked camera with additional data",  # noqa: E501
        "allow_sequences": False,
        "allow_multiple_items": True,
        "allow_version_control": False,
        "extensions": []
    },
    {
        "product_base_type": "rig",
        "identifier": "",
        "product_type_items": [],
        "label": "Rig",
        "icon": "accessibility",
        "default_variants": [],
        "description": "CG rig file",
        "detailed_description": "CG rigged character or prop. Rig should be clean of any extra data and directly loadable into it's respective application\t",  # noqa: E501
        "allow_sequences": False,
        "allow_multiple_items": False,
        "allow_version_control": False,
        "extensions": [
            ".ma",
            ".blend",
            ".hip",
            ".hda"
        ]
    },
    {
        "product_base_type": "simpleUnrealTexture",
        "identifier": "",
        "product_type_items": [],
        "label": "Simple UE texture",
        "icon": "texture",
        "default_variants": [],
        "description": "Simple Unreal Engine texture",
        "detailed_description": "Texture files with Unreal Engine naming conventions",  # noqa: E501
        "allow_sequences": False,
        "allow_multiple_items": True,
        "allow_version_control": False,
        "extensions": []
    },
    {
        "product_base_type": "audio",
        "identifier": "",
        "product_type_items": [],
        "label": "Audio ",
        "icon": "music_note",
        "default_variants": [
            "Main"
        ],
        "description": "Audio product",
        "detailed_description": "Audio files for review or final delivery",
        "allow_sequences": False,
        "allow_multiple_items": False,
        "allow_version_control": False,
        "extensions": [
            ".wav"
        ]
    }
]
