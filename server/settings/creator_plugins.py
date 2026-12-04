from typing import Any

from ayon_server.exceptions import BadRequestException
from ayon_server.settings import (
    BaseSettingsModel,
    SettingsField,
    folder_types_enum,
    task_types_enum,
)
from ayon_server.settings.validators import ensure_unique_names
from pydantic import root_validator, validator


class ProductTypeItemModel(BaseSettingsModel):
    _layout = "compact"
    product_type: str = SettingsField(
        title="Product type",
        description="Product type name",
    )
    label: str = SettingsField(
        "",
        title="Label",
        description="Label to display in UI for the product type",
    )


class BatchMovieCreatorPlugin(BaseSettingsModel):
    """Allows to publish multiple video files in one go. Name of matching
     folder is parsed from file names ('folder.mov', 'folder_v001.mov',
     'my_folder_to_publish.mov')"""

    default_variants: list[str] = SettingsField(
        title="Default variants",
        default_factory=list
    )
    default_tasks: list[str] = SettingsField(
        title="Default tasks",
        default_factory=list
    )
    extensions: list[str] = SettingsField(
        title="Extensions",
        default_factory=list
    )
    product_types: list[str] = SettingsField(
        title="Product types",
        default_factory=list
    )


def _passing_data_type_enum() -> list[dict[str, str]]:
    return [
        {"value": "version_data", "label": "Version"},
        {"value": "representation_data", "label": "Representation"},
        {"value": "instance_data", "label": "Publish instance (advanced)"},
    ]


class CSVColumnPassingDataMappingModel(BaseSettingsModel):
    _layout = "compact"
    passing_data_type: str = SettingsField(
        title="Store on",
        default="version_data",
        enum_resolver=_passing_data_type_enum,
        description=(
            "- **Version**: the published version. Rows of the same"
            " version share it.\n"
            "- **Representation**: the representation of this row's file.\n"
            "- **Publish instance (advanced)**: only handed to other"
            " publish plugins as `instance.data[<key>]`, not stored"
            " by itself."
        ),
    )
    name: str = SettingsField(
        title="Key",
        default="",
        description=(
            "Name to store the value under, e.g. `vendor`. If it matches"
            " an attribute name of the version or representation, that"
            " attribute is set. Otherwise the value goes into the entity's"
            " data."
        ),
    )


def _processing_type_enum() -> list[dict[str, str]]:
    return [
        {"value": "processing_data", "label": "Built-in ingest column"},
        {"value": "passing_data", "label": "Custom data"},
    ]


def _value_type_enum() -> list[dict[str, str]]:
    return [
        {"value": "text", "label": "Text"},
        {"value": "number", "label": "Integer"},
        {"value": "decimal", "label": "Decimal"},
        {"value": "bool", "label": "Boolean"},
    ]


class ColumnItemModel(BaseSettingsModel):
    name: str = SettingsField(
        title="Column header",
        default="",
        description=(
            "Header of the column in the CSV file. It must match exactly,"
            " including capitals and spaces between words."
        ),
    )
    processing_type: str = SettingsField(
        title="Use as",
        default="processing_data",
        enum_resolver=_processing_type_enum,
        conditional_enum=True,
        description=(
            "- **Built-in ingest column**: the ingest itself reads it, e.g."
            " to know which file to publish to which folder and task. Only"
            " built-in headers, like `File Path` or `Frame Start`, do"
            " something; other headers are ignored.\n"
            "- **Custom data**: store the value on the published version"
            " or representation, under a key you choose."
        ),
    )
    passing_data: CSVColumnPassingDataMappingModel = SettingsField(
        title="Custom data",
        default_factory=CSVColumnPassingDataMappingModel,
    )
    type: str = SettingsField(
        title="Value type",
        default="text",
        enum_resolver=_value_type_enum,
        description=(
            "How a cell is read. *Integer* and *Decimal* cells become"
            " numbers. *Boolean* cells are true only when they read `True`"
            " or `true`."
        ),
    )
    required_column: bool = SettingsField(
        title="Required",
        default=False,
        description=(
            "The CSV file must have this column and every row must fill"
            " it in."
        ),
    )
    default: str = SettingsField(
        title="Default value",
        default="",
        description=(
            "Used when a cell is empty. Built-in number columns ignore it:"
            " when the folder or task has a matching attribute, like frame"
            " range, handles or FPS, that value is used instead."
        ),
    )
    validation_pattern: str = SettingsField(
        title="Validation regex",
        default="^(.*)$",
        description=(
            "Regular expression the values in this column must match, e.g."
            " `^(\\d+)$` for whole numbers. `^(.*)$` accepts anything."
        ),
    )

    @root_validator(pre=True)
    def validate_passing_data_name(
        cls,
        values: dict[str, Any],
    ) -> dict[str, Any]:
        # only validate if passing_data.name is not set in case processing_type
        # is set to passing_data
        if (
            values.get("processing_type") == "passing_data" and
            not values.get("passing_data", {}).get("name")
        ):
            raise ValueError(
                f"Column '{values.get('name')}' is used as Custom data,"
                " so it needs a Key to store the value under."
            )
        return values


def _csv_precreate_on_failure_enum() -> list:
    return [
        {"label": "Stop with an error", "value": "error"},
        {"label": "Leave out and report", "value": "ignore"},
    ]


class ExistingVersionsPrevalidationItemModel(BaseSettingsModel):
    """A product's version already exists or is lower than the latest one."""
    _layout = "expanded"

    mode: str = SettingsField(
        title="Existing Versions",
        default="error",
        enum_resolver=_csv_precreate_on_failure_enum,
    )


class WrongFramerangePrevalidationItemModel(BaseSettingsModel):
    """The files' frame count doesn't match the task or folder frame range."""
    _layout = "expanded"

    mode: str = SettingsField(
        title="Wrong Framerange",
        default="error",
        enum_resolver=_csv_precreate_on_failure_enum,
    )


class FolderDoesNotExistPrevalidationItemModel(BaseSettingsModel):
    """A row has no `Folder Path` and no folder matches its `Folder Name`."""
    _layout = "expanded"

    mode: str = SettingsField(
        title="Folder Does Not Exist",
        default="error",
        enum_resolver=_csv_precreate_on_failure_enum,
    )


class FolderNameDuplicityPrevalidationItemModel(BaseSettingsModel):
    """A row's `Folder Name` matches more than one folder."""
    _layout = "expanded"

    mode: str = SettingsField(
        title="Folder Name Duplicity",
        default="error",
        enum_resolver=_csv_precreate_on_failure_enum,
    )


class MissingFrameRangeValuesPrevalidationItemModel(BaseSettingsModel):
    """A row has no frame range and its folder has none to fall back to."""
    _layout = "expanded"

    mode: str = SettingsField(
        title="Missing Frame Range Values",
        default="error",
        enum_resolver=_csv_precreate_on_failure_enum,
    )


def _csv_video_readable_mode_enum() -> list:
    return [
        {"label": "Don't check", "value": "skip"},
        {"label": "Stop with an error", "value": "error"},
        {"label": "Leave out and report", "value": "ignore"},
    ]


class ReadableVideosPrevalidationItemModel(BaseSettingsModel):
    """A video can't be read by `ffprobe`. Slow on big batches."""
    _layout = "expanded"

    mode: str = SettingsField(
        title="Readable Videos (ffprobe)",
        default="skip",
        enum_resolver=_csv_video_readable_mode_enum,
    )


class PrevalidationModel(BaseSettingsModel):
    """What to do when a CSV row fails a check, before anything is published.

    - *Stop with an error*: nothing is published.
    - *Leave out and report*: publish the rest, report what was left out.
    """

    existing_versions: ExistingVersionsPrevalidationItemModel = SettingsField(
        title="Existing Versions",
        default_factory=ExistingVersionsPrevalidationItemModel,
    )
    wrong_framerange: WrongFramerangePrevalidationItemModel = SettingsField(
        title="Wrong Framerange",
        default_factory=WrongFramerangePrevalidationItemModel,
    )
    folder_not_exists: FolderDoesNotExistPrevalidationItemModel = SettingsField(  # noqa
        title="Folder Does Not Exist",
        default_factory=FolderDoesNotExistPrevalidationItemModel,
    )
    folder_name_duplicity: FolderNameDuplicityPrevalidationItemModel = SettingsField(  # noqa
        title="Folder Name Duplicity",
        default_factory=FolderNameDuplicityPrevalidationItemModel,
    )
    missing_frame_range_values: MissingFrameRangeValuesPrevalidationItemModel = SettingsField(  # noqa
        title="Missing Frame Range Values",
        default_factory=MissingFrameRangeValuesPrevalidationItemModel,
    )
    readable_videos: ReadableVideosPrevalidationItemModel = SettingsField(
        title="Readable Videos (ffprobe)",
        default_factory=ReadableVideosPrevalidationItemModel,
    )


class ColumnConfigModel(BaseSettingsModel):
    """The columns of the CSV file and what the ingest does with each one.

    - Each CSV row is one file to publish.
    - Rows with the same folder, task, product and version form one version.
    - **Built-in ingest columns** tell the ingest what to publish and where.
    - **Custom data** columns are your own, e.g. a vendor or client shot code.

    Keep the built-in columns in the list. Untick *Required* to make one
    optional:

    - Context: `File Path`, `Folder Path`, `Folder Name`, `Task Name`
    - Product: `Product Type`, `Product Base Type`, `Variant`
    - Version: `Version`, `Version Comment`, `Version Thumbnail`
    - Frames: `Frame Start`, `Frame End`, `Handle Start`, `Handle End`,
      `FPS`, `Slate Exists`
    - Representation: `Representation`, `Representation Colorspace`,
      `Representation Tags`
    - Shot: `Shot Width`, `Shot Height`, `Shot Pixel Aspect`
    """

    csv_delimiter: str = SettingsField(
        title="CSV delimiter",
        default=",",
        description="Character between the values of a row, e.g. `,` or `;`.",
    )

    columns: list[ColumnItemModel] = SettingsField(
        title="Columns",
        default_factory=list,
        description="One item per CSV column, matched by its header.",
    )

    @validator("columns")
    def validate_unique_outputs(cls, value):
        ensure_unique_names(value)
        return value


def list_type_enum():
    return [
        {"label": "Generic", "value": "generic"},
        {"label": "Review Session", "value": "review-session"},
    ]


def list_folder_scope_def():
    return [
        {"label": "Scope folder to all views", "value": "all"},
        {"label": "Scope to the list type", "value": "list_type"},
    ]


class EntityListFolderModel(BaseSettingsModel):
    """Folder must have label and can be scoped to views.

    Scope of the folder can be defined for all views or use just the view
        matching list type of created list. In case the list folder already
        exists the settings are not used and we just make sure the list can
        be seen under the folder.

    """
    _layout = "expanded"
    label: str = SettingsField(
        "",
        title="Folder label",
        description=(
            "The label of the folder to create. \n"
            "Also supports Anatomy formattable template keys.\n"
            "CSV ingest related keys: {csv_basename}, {csv_parent_dir}"
        ),
    )
    # Don't use explicit scope enum, rather ask if the folder should be seen
    #   everywhere or just in the list type matching created list.
    scope_def: str = SettingsField(
        "all",
        enum_resolver=list_folder_scope_def,
        title="Scope",
    )


class ListProfileModel(BaseSettingsModel):
    _layout = "expanded"
    task_types: list[str] = SettingsField(
        default_factory=list,
        title="Task Types",
        enum_resolver=task_types_enum,
        description=(
            "The current create context task type to filter against. This"
            " allows to filter the profile to only be valid if currently "
            " creating from within that task type."
        ),
        section="Filter",
    )
    task_names: list[str] = SettingsField(
        default_factory=list,
        title="Task names",
        description="The task names to match this profile to.",
    )
    product_base_types: list[str] = SettingsField(
        default_factory=list,
        title="Product base types",
        description=(
            "The product base types to match this profile to. When matched,"
            " the settings below would apply to the instance as default"
            " attributes."
        )
    )
    product_names: list[str] = SettingsField(
        default_factory=list,
        title="Product names",
        description="The product names to match this profile to.",
    )
    list_name: str = SettingsField(
        "{csv_basename}-{yy}{mm}{dd}",
        title="List Name",
        description=(
            "Anatomy formattable template for the name. \n"
            "CSV ingest related keys: {csv_basename}, {csv_parent_dir}"
        ),
        section="List configuration",
    )
    list_type: str = SettingsField(
        "generic",
        title="List type",
        description="Define what type of list this profile represents.",
        enum_resolver=list_type_enum,

    )
    list_folders: list[EntityListFolderModel] = SettingsField(
        default_factory=list,
        title="List folders",
        description="Folder hierarchy formed from top to bottom.",
    )


class ListConfigModel(BaseSettingsModel):
    """Add the published versions to an entity list, e.g. a review session.

    The profile that best matches a version's product and task picks the
    list.
    """

    enabled: bool = SettingsField(
        title="Enabled",
        default=False
    )
    profiles: list[ListProfileModel] = SettingsField(
        title="Profiles",
        default_factory=list
    )


class RepresentationItemModel(BaseSettingsModel):
    _layout = "expanded"
    name: str = SettingsField(
        title="Name",
        default="",
        description=(
            "Representation name, as written in the `Representation` column"
            " of the CSV."
        ),
    )

    extensions: list[str] = SettingsField(
        title="Extensions",
        default_factory=list,
        description=(
            "File extensions allowed for this representation, e.g. `.exr`."
        ),
    )

    @validator("extensions")
    def validate_extension(cls, value):
        for ext in value:
            if not ext.startswith("."):
                raise BadRequestException(
                    f"Extension must start with '.': {ext}"
                )
        return value


class RepresentationConfigModel(BaseSettingsModel):
    """The representations a CSV row can publish its file as.

    - The `Representation` column picks one of the names below.
    - The row's file must have one of its extensions.
    """

    tags_delimiter: str = SettingsField(
        title="Tags delimiter",
        default=";",
        description=(
            "Character between tags in the `Representation Tags` column,"
            " e.g. `review;burnin`."
        ),
    )

    default_tags: list[str] = SettingsField(
        title="Default tags",
        default_factory=list,
        description=(
            "Tags for rows whose `Representation Tags` cell is empty."
        ),
    )

    representations: list[RepresentationItemModel] = SettingsField(
        title="Representations",
        default_factory=list
    )

    @validator("representations")
    def validate_unique_outputs(cls, value):
        ensure_unique_names(value)
        return value


class FolderTypeRegexItem(BaseSettingsModel):
    _layout = "compact"
    regex: str = SettingsField("", title="Folder Regex")
    folder_type: str = SettingsField(
        "Folder",
        title="Folder Type",
        enum_resolver=folder_types_enum,
        description=(
            "Project's Anatomy folder type to create when regex matches."),
    )


class TaskTypeRegexItem(BaseSettingsModel):
    _layout = "compact"
    regex: str = SettingsField("", title="Task Regex")
    task_type: str = SettingsField(
        "Generic",
        title="Task Type",
        enum_resolver=task_types_enum,
        description=(
            "New task type to create when regex matches."),
    )


class FolderCreationConfigModel(BaseSettingsModel):
    """Create the folders and tasks from the CSV that don't exist yet.

    - When disabled, a missing folder or task stops the ingest.
    - A new folder or task gets the type of the first regex matching its
      name, or else the default type.
    """

    enabled: bool = SettingsField(
        title="Enabled folder creation",
        default=False,
    )
    folder_create_type: str = SettingsField(
        "Folder",
        title="Default Folder Type",
        enum_resolver=folder_types_enum,
        description=(
            "Default folder type for new folder(s) creation."),
        section="Folder Settings"
    )
    folder_type_regexes: list[FolderTypeRegexItem] = SettingsField(
        default_factory=list,
        description=(
            "Using Regex expressions to create missing folders. \n"
            "Those can be used to define which folder types are used for new "
            "folder creation depending on their names."
        )
    )
    task_create_type: str = SettingsField(
        "",
        title="Default Task Type",
        enum_resolver=task_types_enum,
        description=(
            "Default task type for new task(s) creation."),
        section="Task Settings"
    )
    task_type_regexes: list[TaskTypeRegexItem] = SettingsField(
        default_factory=list,
        description=(
            "Using Regex expressions to create missing tasks. \n"
            "Those can be used to define which task types are used for new "
            "folder+task creation depending on their names."
        )
    )


class PSDWorkfileCreatorPluginModel(BaseSettingsModel):
    """Creates the workfile and image publish instances together.

    For .psd which could be both workfile and image product base type.
    """
    enabled: bool = SettingsField(
        title="Enabled",
        default=True,
    )
    default_variants: list[str] = SettingsField(
        title="Default variants",
        default_factory=list,
    )
    workfile_product_types: list[str] = SettingsField(
        title="Workfile product types",
        default_factory=list,
    )
    image_product_types: list[str] = SettingsField(
        title="Image  product types",
        default_factory=list,
    )


class IngestCSVPresetModel(BaseSettingsModel):
    """A CSV layout artists can pick when they ingest a CSV file."""
    name: str = SettingsField(
        "Default",
        title="Name",
        description="Shown in the *Preset* menu of the CSV Ingest creator.",
    )
    prevalidation: PrevalidationModel = SettingsField(
        title="Prevalidation",
        default_factory=PrevalidationModel,
        section="Prevalidation",
    )
    columns_config: ColumnConfigModel = SettingsField(
        title="Columns config",
        default_factory=ColumnConfigModel
    )
    representations_config: RepresentationConfigModel = SettingsField(
        title="Representations config",
        default_factory=RepresentationConfigModel
    )
    folder_creation_config: FolderCreationConfigModel = SettingsField(
        title="Folder creation config",
        default_factory=FolderCreationConfigModel
    )
    list_config: ListConfigModel = SettingsField(
        title="List config",
        default_factory=ListConfigModel
    )


class IngestCSVPluginModel(BaseSettingsModel):
    """Publish many files at once from one CSV file.

    The CSV lists each file with the folder, task, product and version to
    publish it to. Artists pick a preset and the CSV file in the CSV Ingest
    creator of Tray Publisher.
    """

    enabled: bool = SettingsField(
        title="Enabled",
        default=False
    )

    presets: list[IngestCSVPresetModel] = SettingsField(
        title="Presets",
        default_factory=list
    )


class TextureCreatorPluginModel(BaseSettingsModel):
    """Texture files or UDIM sequences creator"""
    enabled: bool = SettingsField(
        title="Enabled",
        default=True,
    )
    default_variants: list[str] = SettingsField(
        title="Default variants",
        default_factory=list
    )
    extensions: list[str] = SettingsField(
        title="Extensions",
        default_factory=list,
        description=(
            "List of file extensions that are allowed as textures."
        )
    )
    product_type_items: list[ProductTypeItemModel] = SettingsField(
        default_factory=list,
        title="Product type items",
        description=(
            "Optional list of product types that this plugin can create."
        )
    )


class TrayPublisherCreatePluginsModel(BaseSettingsModel):
    BatchMovieCreator: BatchMovieCreatorPlugin = SettingsField(
        title="Batch Movie Creator",
        default_factory=BatchMovieCreatorPlugin
    )
    PSDWorkfileCreator: PSDWorkfileCreatorPluginModel = SettingsField(
        title="PSD Workfile + Image Creator",
        default_factory=PSDWorkfileCreatorPluginModel,
    )
    IngestCSV: IngestCSVPluginModel = SettingsField(
        title="Ingest CSV",
        default_factory=IngestCSVPluginModel
    )
    TextureCreator: TextureCreatorPluginModel = SettingsField(
        title="Texture",
        default_factory=TextureCreatorPluginModel,
    )


DEFAULT_CREATORS = {
    "BatchMovieCreator": {
        "default_variants": ["Main"],
        "default_tasks": ["Compositing"],
        "extensions": [".mov"],
        "product_types": [],
    },
    "PSDWorkfileCreator": {
        "enabled": False,
        "default_variants": ["Main"],
        "workfile_product_types": [],
        "image_product_types": [],
    },
    "IngestCSV": {
        "enabled": True,
        "presets": [
            {
                "name": "Default",
                "prevalidation": {
                    "existing_versions": {"mode": "error"},
                    "wrong_framerange": {"mode": "error"},
                    "folder_not_exists": {"mode": "error"},
                    "folder_name_duplicity": {"mode": "error"},
                    "missing_frame_range_values": {"mode": "error"},
                    "readable_videos": {"mode": "skip"},
                },
                "columns_config": {
                    "csv_delimiter": ",",
                    "columns": [
                        {
                            "name": "File Path",
                            "type": "text",
                            "default": "",
                            "required_column": True,
                            "validation_pattern": "^([a-zA-Z\\:\\ 0-9#\\-\\._\\\\/]*)$"  # noqa: E501
                        },
                        {
                            "name": "Folder Path",
                            "type": "text",
                            "default": "",
                            "required_column": True,
                            "validation_pattern": "^([a-zA-Z0-9_\\/]*)$"
                        },
                        {
                            "name": "Folder Name",
                            "type": "text",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^([a-zA-Z0-9_]*)$"
                        },
                        {
                            "name": "Task Name",
                            "type": "text",
                            "default": "",
                            "required_column": True,
                            "validation_pattern": "^(.*)$"
                        },
                        {
                            "name": "Product Base Type",
                            "type": "text",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(.*)$"
                        },
                        {
                            "name": "Product Type",
                            "type": "text",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(.*)$"
                        },
                        {
                            "name": "Variant",
                            "type": "text",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(.*)$"
                        },
                        {
                            "name": "Version",
                            "type": "number",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(\\d{1,3})$"
                        },
                        {
                            "name": "Version Comment",
                            "type": "text",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(.*)$"
                        },
                        {
                            "name": "Version Thumbnail",
                            "type": "text",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^([a-zA-Z\\:\\ 0-9#\\-\\._\\\\/]*)$"  # noqa: E501
                        },
                        {
                            "name": "Frame Start",
                            "type": "number",
                            "default": "",
                            "required_column": True,
                            "validation_pattern": "^(\\d{1,8})$"
                        },
                        {
                            "name": "Frame End",
                            "type": "number",
                            "default": "",
                            "required_column": True,
                            "validation_pattern": "^(\\d{1,8})$"
                        },
                        {
                            "name": "Handle Start",
                            "type": "number",
                            "default": "",
                            "required_column": True,
                            "validation_pattern": "^(\\d+)$"
                        },
                        {
                            "name": "Handle End",
                            "type": "number",
                            "default": "",
                            "required_column": True,
                            "validation_pattern": "^(\\d+)$"
                        },
                        {
                            "name": "FPS",
                            "type": "decimal",
                            "default": "",
                            "required_column": True,
                            "validation_pattern": "^[0-9]*\\.[0-9]+$|^[0-9]+$"
                        },
                        {
                            "name": "Slate Exists",
                            "type": "bool",
                            "default": "True",
                            "required_column": False,
                            "validation_pattern": "(True|False)"
                        },
                        {
                            "name": "Representation",
                            "type": "text",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(.*)$"
                        },
                        {
                            "name": "Representation Colorspace",
                            "type": "text",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(.*)$"
                        },
                        {
                            "name": "Representation Tags",
                            "type": "text",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(.*)$"
                        },
                        {
                            "name": "Shot Height",
                            "type": "number",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(\\d*)$"
                        },
                        {
                            "name": "Shot Width",
                            "type": "number",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(\\d*)$"
                        },
                        {
                            "name": "Shot Pixel Aspect",
                            "type": "decimal",
                            "default": "",
                            "required_column": False,
                            "validation_pattern": "^(\\d*.?\\d*)$"
                        },
                    ]
                },
                "representations_config": {
                    "tags_delimiter": ";",
                    "default_tags": [
                        "review"
                    ],
                    "representations": [
                        {
                            "name": "preview",
                            "extensions": [
                                ".mp4",
                                ".mov"
                            ]
                        },
                        {
                            "name": "exr",
                            "extensions": [
                                ".exr"
                            ]
                        },
                        {
                            "name": "edit",
                            "extensions": [
                                ".mov"
                            ]
                        },
                        {
                            "name": "review",
                            "extensions": [
                                ".mov"
                            ]
                        },
                        {
                            "name": "nuke",
                            "extensions": [
                                ".nk"
                            ]
                        }
                    ]
                },
                "folder_creation_config": {
                    "enabled": False,
                    "folder_type_regexes": [
                        {"regex": "(sh.*)", "folder_type": "Shot"},
                        {"regex": "(seq.*)", "folder_type": "Sequence"}
                    ],
                    "folder_create_type": "Folder",
                    "task_type_regexes": [],
                    "task_create_type": "Generic",
                },
                "list_config": {
                    "enabled": False,
                    "profiles": [],
                },
            }
        ]
    },
    "TextureCreator": {
        "enabled": True,
        "default_variants": [
            "Main"
        ],
        "extensions": [
            ".mov", ".mp4", ".mxf", ".m4v", ".mpg", ".exr", ".dpx", ".tif",
            ".png", ".jpg", ".tga", ".tx"
        ]
    },
}
