# -*- coding: utf-8 -*-
"""Creator of online files.

Online file retain their original name and use it as product name. To
avoid conflicts, this creator checks if product with this name already
exists under selected folder.
"""
from pathlib import Path

from ayon_core.lib import MaterialSymbolsIcon
from ayon_core.lib.attribute_definitions import FileDef
from ayon_core.pipeline import (
    CreatedInstance,
    CreatorError
)
from ayon_traypublisher.api.plugin import (
    TrayPublishCreator,
    REVIEW_EXTENSIONS
)


class OnlineCreator(TrayPublishCreator):
    """Creates instance from file and retains its original name."""

    identifier = "io.ayon.creators.traypublisher.online"
    label = "Online"
    product_base_type = "online"
    product_type = product_base_type
    icon = MaterialSymbolsIcon("upload_file")
    description = "Publish file retaining its original file name"
    extensions = [".mov", ".mp4", ".mxf", ".m4v", ".mpg", ".exr",
                  ".dpx", ".tif", ".png", ".jpg"]

    def get_detail_description(self):
        return """# Create file retaining its original file name.

        This will publish files using template helping to retain original
        file name and that file name is used as product name.

        Bz default it tries to guard against multiple publishes of the same
        file."""

    def create(self, product_name, instance_data, pre_create_data):
        repr_file = pre_create_data.get("representation_files")
        if not repr_file:
            raise CreatorError("No files specified")

        files = repr_file.get("filenames")
        if not files:
            # this should never happen
            raise CreatorError("Missing files from representation")

        origin_basename = Path(files[0]).stem
        instance_data["originalBasename"] = origin_basename
        product_name = origin_basename

        # Pass pre-create attributes to instance creator attributes
        instance_data["creator_attributes"] = pre_create_data

        product_type = instance_data.get("productType")
        if not product_type:
            product_type = self.product_base_type
        # Create new instance
        new_instance = CreatedInstance(
            product_base_type=self.product_base_type,
            product_type=product_type,
            product_name=product_name,
            data=instance_data,
            creator=self,
        )
        self._store_new_instance(new_instance)

    def get_instance_attr_defs(self):
        return self.get_pre_create_attr_defs()

    def get_pre_create_attr_defs(self):
        return [
            FileDef(
                "representation_files",
                folders=False,
                extensions=self.extensions,
                allow_sequences=True,
                single_item=True,
                label="Representation",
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

    def get_product_name(
        self,
        project_name,
        folder_entity,
        task_entity,
        variant,
        host_name=None,
        instance=None,
        project_entity=None,
        product_type=None,
    ):
        if instance is None:
            return "{originalBasename}"

        return instance.data["productName"]
