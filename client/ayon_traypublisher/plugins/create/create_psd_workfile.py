# -*- coding: utf-8 -*-
import copy
import inspect
from typing import Optional

from ayon_core.lib import FileDef, BoolDef, EnumDef, MaterialSymbolsIcon
from ayon_core.pipeline import (
    CreatedInstance,
    CreatorError,
)
from ayon_traypublisher.api.plugin import (
    TrayPublishCreator,
    HiddenTrayPublishCreator
)


class PSDWorkfileCreator(TrayPublishCreator):
    """Creates additional image publish instance for provided workfile."""

    identifier = "io.ayon.creators.traypublisher.psd_workfile_image.workfile"
    label = "PSD Workfile + Image"
    group_label = "Workfile"
    icon = MaterialSymbolsIcon("home_repair_service")
    description = (
        "Creates additional image publish instances for provided workfile."
    )
    product_base_type = "workfile"
    product_type = product_base_type
    settings_category = "traypublisher"

    default_variants = ["Main"]
    workfile_product_types = []
    image_product_types = []

    def get_detail_description(self):
        return inspect.cleandoc("""# Workfile + Image

        Basic creator that creates image publish instances alongside the main
        workfile instance.

        Matches existing workflow in WebPublisher
            ayon+settings://webpublisher/publish/CollectPublishedFiles/task_type_to_product_type/0/value/0/additional_product_types

        .psd workfile could be used both as `workfile` and `image` product.
        Different combos are not currently expected.
        """)  # noqa: E501

    def create(self, product_name, instance_data, pre_create_data):
        repr_file = pre_create_data.get("filepath")
        if not repr_file:
            raise CreatorError("No files specified")

        instance_data["creator_attributes"] = {
            "filepath": repr_file,
        }

        workfile_product_type = pre_create_data.get("workfile_product_type")
        if not workfile_product_type:
            workfile_product_type = "workfile"
        image_product_type = pre_create_data.get("image_product_type")
        if not image_product_type:
            image_product_type = "image"

        instance_data["default_variants"] = self.default_variants

        workfile_instance = CreatedInstance(
            product_base_type=self.product_base_type,
            product_type=workfile_product_type,
            product_name=product_name,
            data=instance_data,
            creator=self,
        )

        self._store_new_instance(workfile_instance)

        image_creator = self._get_hidden_creator(
            "io.ayon.creators.traypublisher.psd_workfile_image.image"
        )
        if not image_creator:
            raise CreatorError("Image creator not found")

        add_review_family = pre_create_data.get("add_review_family", False)
        image_instance_data = copy.deepcopy(instance_data)
        image_instance_data["creator_attributes"]["add_review_family"] = (
            add_review_family
        )
        image_instance_data["productType"] = image_product_type

        image_creator.create(image_instance_data)

    def _get_hidden_creator(self, identifier):
        creator = self.create_context.creators.get(identifier)
        if creator is None:
            self.log.debug(
                "Creator '%s' not found in create_context.creators", identifier
            )
        return creator

    def get_pre_create_attr_defs(self):
        workfile_product_types = self.workfile_product_types
        image_product_types = self.image_product_types
        if not workfile_product_types:
            workfile_product_types = ["workfile"]
        if not image_product_types:
            image_product_types = ["image"]

        return [
            FileDef(
                "filepath",
                folders=False,
                extensions=[".psd"],
                allow_sequences=False,
                single_item=True,
                label="PSD file",
            ),
            BoolDef(
                "add_review_family",
                default=True,
                label="Review"
            ),
            EnumDef(
                "workfile_product_type",
                label="Workfile product type",
                items=workfile_product_types,
            ),
            EnumDef(
                "image_product_type",
                label="Image product type",
                items=image_product_types,
            ),
        ]

    def get_instance_attr_defs(self):
        return [
            FileDef(
                "filepath",
                folders=False,
                extensions=[".psd"],
                allow_sequences=False,
                single_item=True,
                label="PSD file",
            )
        ]


class ImageComboCreator(HiddenTrayPublishCreator):
    """Creates image instance."""

    identifier = "io.ayon.creators.traypublisher.psd_workfile_image.image"
    label = "Image"
    host_name = "traypublisher"
    product_base_type = "image"
    product_type = product_base_type
    icon = MaterialSymbolsIcon("imagesmode")

    def create(self, instance_data):
        project_entity = self.create_context.get_current_project_entity()
        folder_path: str = instance_data["folderPath"]
        task_name: Optional[str] = instance_data.get("task")
        # get_current_folder_entity returns None
        folder_entity = self.create_context.get_folder_entity(folder_path)
        task_entity = self.create_context.get_task_entity(
            folder_path, task_name
        )

        project_name = project_entity["name"]
        host_name = self.create_context.host_name

        variant = (
            instance_data.get("variant") or
            next(iter(instance_data["default_variants"]), None)
        )
        product_type = instance_data.get("productType")
        if not product_type:
            product_type = self.product_base_type
        product_name = self.get_product_name(
            project_name=project_name,
            project_entity=project_entity,
            folder_entity=folder_entity,
            task_entity=task_entity,
            variant=variant,
            host_name=host_name,
        )
        new_instance = CreatedInstance(
            product_type=product_type,
            product_base_type=self.product_base_type,
            product_name=product_name,
            data=instance_data,
            creator=self,
        )

        self._store_new_instance(new_instance)

        return new_instance

    def get_instance_attr_defs(self):
        return [
            FileDef(
                "filepath",
                folders=False,
                extensions=[".psd"],
                allow_sequences=False,
                single_item=True,
                label="PSD file",
            ),
            BoolDef(
                "add_review_family",
                default=True,
                label="Review"
            ),
        ]
