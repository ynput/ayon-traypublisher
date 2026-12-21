import ayon_api
import qtmaterialsymbols

from ayon_core.lib import MaterialSymbolsIcon
from ayon_core.lib.attribute_definitions import (
    FileDef,
    BoolDef,
    NumberDef,
    UISeparatorDef,
)
from ayon_core.lib.transcoding import IMAGE_EXTENSIONS, VIDEO_EXTENSIONS
from ayon_core.pipeline.create import (
    Creator,
    HiddenCreator,
    CreatedInstance,
    cache_and_get_instances,
    PRE_CREATE_THUMBNAIL_KEY,
)
from .pipeline import (
    list_instances,
    update_instances,
    remove_instances,
    HostContext,
)

REVIEW_EXTENSIONS = set(IMAGE_EXTENSIONS) | set(VIDEO_EXTENSIONS)
SHARED_DATA_KEY = "ayon.traypublisher.instances"


def _get_icon_from_settings(icon_name):
    """Convert creator icon from settings to icon definition.

    Settings store Material Symbols icon names, e.g. 'photo_library'.
    Settings saved before may still contain qtawesome icon names, e.g.
    'fa.file', 'mdi.camera-image' or 'child' (without font prefix). Those
    are passed through as a string which the Publisher still renders
    with qtawesome.

    Args:
        icon_name (str): Icon name from settings.

    Returns:
        Optional[Union[MaterialSymbolsIcon, str]]: Icon definition.

    """
    if not icon_name:
        return None
    # Material Symbols names never contain '.' or '-'
    if "." in icon_name or "-" in icon_name:
        return icon_name
    if qtmaterialsymbols.get_icon_name_char(icon_name) is None:
        return icon_name
    return MaterialSymbolsIcon(icon_name)


class HiddenTrayPublishCreator(HiddenCreator):
    host_name = "traypublisher"
    settings_category = "traypublisher"

    skip_discovery = True

    def collect_instances(self):
        instances_by_identifier = cache_and_get_instances(
            self, SHARED_DATA_KEY, list_instances
        )
        for instance_data in instances_by_identifier[self.identifier]:
            instance = CreatedInstance.from_existing(instance_data, self)
            self._add_instance_to_context(instance)

    def update_instances(self, update_list):
        update_instances(update_list)

    def remove_instances(self, instances):
        remove_instances(instances)
        for instance in instances:
            self._remove_instance_from_context(instance)

    def _store_new_instance(self, new_instance):
        """Tray publisher specific method to store instance.

        Instance is stored into "workfile" of traypublisher and also add it
        to CreateContext.

        Args:
            new_instance (CreatedInstance): Instance that should be stored.
        """

        # Host implementation of storing metadata about instance
        HostContext.add_instance(new_instance.data_to_store())
        # Add instance to current context
        self._add_instance_to_context(new_instance)

    def repair_version_conflict(self, created_instance, publish_instance):
        """Repair an instance whose version was explicitly overridden."""
        latest_version = publish_instance.data["latestVersion"]
        next_version = int(latest_version) + 1
        created_instance["version"] = next_version
        publish_instance.data["version"] = next_version


class TrayPublishCreator(Creator):
    create_allow_context_change = True
    host_name = "traypublisher"
    settings_category = "traypublisher"

    skip_discovery = True

    def collect_instances(self):
        instances_by_identifier = cache_and_get_instances(
            self, SHARED_DATA_KEY, list_instances
        )
        for instance_data in instances_by_identifier[self.identifier]:
            instance = CreatedInstance.from_existing(instance_data, self)
            self._add_instance_to_context(instance)

    def update_instances(self, update_list):
        update_instances(update_list)

    def remove_instances(self, instances):
        remove_instances(instances)
        for instance in instances:
            self._remove_instance_from_context(instance)

    def _store_new_instance(self, new_instance):
        """Tray publisher specific method to store instance.

        Instance is stored into "workfile" of traypublisher and also add it
        to CreateContext.

        Args:
            new_instance (CreatedInstance): Instance that should be stored.
        """

        # Host implementation of storing metadata about instance
        HostContext.add_instance(new_instance.data_to_store())
        new_instance.mark_as_stored()

        # Add instance to current context
        self._add_instance_to_context(new_instance)

    def repair_version_conflict(self, created_instance, publish_instance):
        """Repair an instance whose version was explicitly overridden."""
        latest_version = publish_instance.data["latestVersion"]
        next_version = int(latest_version) + 1
        created_instance["version"] = next_version
        publish_instance.data["version"] = next_version


class SettingsCreator(TrayPublishCreator):
    create_allow_context_change = True
    create_allow_thumbnail = True
    allow_version_control = False

    extensions = []

    skip_discovery = True

    def apply_settings(self, project_settings):
        # Ignore apply settings, only convert product type items
        self.product_type_items = self._convert_product_type_items(
            self.product_type_items
        )
        for item in self.product_type_items:
            if not item.label and self.label:
                item.label = f"{self.label} ({item.product_type})"

    def create(self, product_name, data, pre_create_data):
        # Pass precreate data to creator attributes
        thumbnail_path = pre_create_data.pop(PRE_CREATE_THUMBNAIL_KEY, None)

        # Fill 'version_to_use' if version control is enabled
        if self.allow_version_control:
            folder_path = data["folderPath"]
            product_entities_by_folder_path = self._prepare_next_versions(
                [folder_path], [product_name])
            version = product_entities_by_folder_path[folder_path].get(
                product_name
            )
            pre_create_data["version_to_use"] = version
            data["_previous_last_version"] = version

        data["creator_attributes"] = pre_create_data
        data["settings_creator"] = True

        product_type = data.get("productType")
        if not product_type:
            product_type = self.product_base_type
        # Create new instance
        new_instance = CreatedInstance(
            product_base_type=self.product_base_type,
            product_type=product_type,
            product_name=product_name,
            data=data,
            creator=self,
        )

        self._store_new_instance(new_instance)

        if thumbnail_path:
            self.set_instance_thumbnail_path(new_instance.id, thumbnail_path)

    def repair_version_conflict(self, created_instance, publish_instance):
        creator_attributes = created_instance["creator_attributes"]
        if "use_next_version" in creator_attributes:
            creator_attributes["use_next_version"] = True
            return

        super().repair_version_conflict(created_instance, publish_instance)

    def _prepare_next_versions(self, folder_paths, product_names):
        """Prepare next versions for given folder and product names.

        Todos:
            Expect combination of product names by folder path to avoid
                unnecessary server calls for unused products.

        Args:
            folder_paths (Iterable[str]): Folder paths.
            product_names (Iterable[str]): Product names.

        Returns:
            dict[str, dict[str, int]]: Last versions by fodler path
                and product names.
        """

        # Prepare all versions for all combinations to '1'
        # TODO use 'ayon_core.pipeline.version_start' logic
        product_entities_by_folder_path = {
            folder_path: {
                product_name: 1
                for product_name in product_names
            }
            for folder_path in folder_paths
        }
        if not folder_paths or not product_names:
            return product_entities_by_folder_path

        folder_entities = ayon_api.get_folders(
            self.project_name,
            folder_paths=folder_paths,
            fields={"id", "path"}
        )
        folder_paths_by_id = {
            folder_entity["id"]: folder_entity["path"]
            for folder_entity in folder_entities
        }
        product_entities = list(ayon_api.get_products(
            self.project_name,
            folder_ids=folder_paths_by_id.keys(),
            product_names=product_names,
            fields={"id", "name", "folderId"}
        ))

        product_ids = {p["id"] for p in product_entities}
        last_versions = ayon_api.get_last_versions(
            self.project_name,
            product_ids,
            fields={"version", "productId"})

        for product_entity in product_entities:
            product_id = product_entity["id"]
            product_name = product_entity["name"]
            folder_id = product_entity["folderId"]
            folder_path = folder_paths_by_id[folder_id]
            last_version = last_versions.get(product_id)
            version = 0
            if last_version is not None:
                version = last_version["version"]
            product_entities_by_folder_path[folder_path][product_name] += (
                version
            )
        return product_entities_by_folder_path

    def _fill_next_versions(self, instances_data):
        """Fill next version for instances.

        Instances have also stored previous next version to be able to
        recognize if user did enter different version. If version was
        not changed by user, or user set it to '0' the next version will be
        updated by current database state.
        """

        filtered_instance_data = []
        for instance in instances_data:
            previous_last_version = instance.get("_previous_last_version")
            creator_attributes = instance["creator_attributes"]
            use_next_version = creator_attributes.get(
                "use_next_version", True)
            version = creator_attributes.get("version_to_use", 0)
            if (
                use_next_version
                or version == 0
                or version == previous_last_version
            ):
                filtered_instance_data.append(instance)

        folder_paths = {
            instance["folderPath"]
            for instance in filtered_instance_data
        }
        product_names = {
            instance["productName"]
            for instance in filtered_instance_data}
        product_entities_by_folder_path = self._prepare_next_versions(
            folder_paths, product_names
        )
        for instance in filtered_instance_data:
            folder_path = instance["folderPath"]
            product_name = instance["productName"]
            version = (
                product_entities_by_folder_path[folder_path][product_name]
            )
            instance["creator_attributes"]["version_to_use"] = version
            instance["_previous_last_version"] = version

    def collect_instances(self):
        """Collect instances from host.

        Overriden to be able to manage version control attributes. If version
        control is disabled, the attributes will be removed from instances,
        and next versions are filled if is version control enabled.
        """

        instances_by_identifier = cache_and_get_instances(
            self, SHARED_DATA_KEY, list_instances
        )
        instances = instances_by_identifier[self.identifier]
        if not instances:
            return

        if self.allow_version_control:
            self._fill_next_versions(instances)

        for instance_data in instances:
            # Make sure that there are not data related to version control
            #   if plugin does not support it
            if not self.allow_version_control:
                instance_data.pop("_previous_last_version", None)
                creator_attributes = instance_data["creator_attributes"]
                creator_attributes.pop("version_to_use", None)
                creator_attributes.pop("use_next_version", None)

            instance = CreatedInstance.from_existing(instance_data, self)
            self._add_instance_to_context(instance)

    def get_instance_attr_defs(self):
        defs = self.get_pre_create_attr_defs()
        if self.allow_version_control:
            defs += [
                UISeparatorDef(),
                BoolDef(
                    "use_next_version",
                    default=True,
                    label="Use next version",
                ),
                NumberDef(
                    "version_to_use",
                    default=1,
                    minimum=0,
                    maximum=999,
                    label="Version to use",
                )
            ]
        return defs

    def get_pre_create_attr_defs(self):
        # Use same attributes as for instance attributes
        return [
            FileDef(
                "representation_files",
                folders=False,
                extensions=self.extensions,
                allow_sequences=self.allow_sequences,
                single_item=not self.allow_multiple_items,
                label="Representations",
            ),
            FileDef(
                "reviewable",
                folders=False,
                extensions=REVIEW_EXTENSIONS,
                allow_sequences=True,
                single_item=True,
                label="Reviewable representations",
                extensions_label="Single reviewable item"
            )
        ]

    @classmethod
    def from_settings(cls, item_data):
        identifier = item_data["identifier"]
        product_base_type = item_data["product_base_type"]
        if not identifier:
            identifier = f"settings_{product_base_type}"
        return type(
            f"{cls.__name__}{identifier}",
            (cls, ),
            {
                "product_base_type": product_base_type,
                "product_type": product_base_type,
                "identifier": identifier,
                "label": item_data["label"].strip(),
                "icon": _get_icon_from_settings(item_data["icon"]),
                "product_type_items": item_data["product_type_items"],
                "description": item_data["description"],
                "detailed_description": item_data["detailed_description"],
                "extensions": item_data["extensions"],
                "allow_sequences": item_data["allow_sequences"],
                "allow_multiple_items": item_data["allow_multiple_items"],
                "allow_version_control": item_data.get(
                    "allow_version_control", False),
                "default_variants": item_data["default_variants"],
            }
        )
