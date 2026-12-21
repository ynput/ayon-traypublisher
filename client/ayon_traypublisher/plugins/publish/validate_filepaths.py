import os
import pyblish.api
from ayon_core.pipeline import PublishValidationError


class ValidateFilePath(pyblish.api.InstancePlugin):
    """Validate existence of source filepaths on instance.

    Plugins looks into key 'sourceFilepaths' and validate if paths there
    actually exist on disk.

    Also validate if the key is filled but is empty. In that case also
    crashes so do not fill the key if unfilled value should not cause error.

    This is primarily created for Simple Creator instances.
    """

    label = "Validate Filepaths"
    order = pyblish.api.ValidatorOrder - 0.49

    hosts = ["traypublisher"]

    def process(self, instance):
        if "sourceFilepaths" not in instance.data:
            self.log.info(
                "Skipped validation of source filepaths:"
                " instance has no collected 'sourceFilepaths'."
            )
            return

        product_base_type = instance.data["productBaseType"]
        label = instance.data["name"]
        filepaths = instance.data["sourceFilepaths"]
        if not filepaths:
            message = (
                f"No source files are filled in for {product_base_type}"
                f" instance \"{label}\"."
            )
            description = (
                "## No files filled in"
                "\n\nNo files were entered into a required file input."
                "\n\nRefresh the publisher and check instance"
                f" <b>{label}</b>."
            )
            raise PublishValidationError(
                message, "Files not filled in", description
            )

        not_found_files = [
            filepath
            for filepath in filepaths
            if not os.path.exists(filepath)
        ]
        if not_found_files:
            repre_names_by_filepath = self._get_repre_names_by_filepath(
                instance
            )
            lines = []
            for filepath in not_found_files:
                line = f"- {filepath}"
                repre_name = repre_names_by_filepath.get(filepath)
                if repre_name:
                    line += f" (representation \"{repre_name}\")"
                lines.append(line)
            joined_paths = "\n".join(lines)
            message = (
                f"Source files of {product_base_type} instance \"{label}\""
                f" do not exist:\n{joined_paths}"
            )
            description = (
                "## Files not found"
                f"\n\nThese files do not exist:\n\n{joined_paths}"
                "\n\nCheck whether the paths are still available."
            )
            raise PublishValidationError(
                message, "Files not found", description
            )

    @staticmethod
    def _get_repre_names_by_filepath(instance):
        repre_names_by_filepath = {}
        for repre in instance.data.get("representations", []):
            staging_dir = repre.get("stagingDir")
            if not staging_dir:
                continue
            files = repre["files"]
            if isinstance(files, str):
                files = [files]
            for filename in files:
                filepath = os.path.join(staging_dir, filename)
                repre_names_by_filepath[filepath] = repre["name"]
        return repre_names_by_filepath
