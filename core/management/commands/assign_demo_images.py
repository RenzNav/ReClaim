from pathlib import Path
import shutil

from django.conf import settings
from django.core.management.base import BaseCommand

from core.models import Listing


class Command(BaseCommand):
    help = 'Assign demonstration photographs to existing listings'

    def handle(self, *args, **kwargs):

        # Locate the source and destination image folders
        source_folder = Path(settings.MEDIA_ROOT) / 'demo_listing_images'
        destination_folder = Path(settings.MEDIA_ROOT) / 'listings'

        destination_folder.mkdir(parents=True, exist_ok=True)

        # Match each listing ID to an appropriate photograph
        image_assignments = {
            1: 'bottles2.png',
            3: 'bottles3.png',
            4: 'bottles2.png',
            5: 'bottles6.png',
            6: 'bottles2.png',
            7: 'bottles2.png',
            8: 'bottles1.png',
            9: 'bottles7.png',
            10: 'bottles2.png',
            11: 'bottles6.png',
            12: 'bottles5.png',
            13: 'bottles6.png',
            14: 'bottles2.png',
            15: 'bottles5.png',
            16: 'bottles1.png',
            17: 'bottles6.png',
            18: 'bottles5.png',
            19: 'bottles3.png',
            20: 'bottles2.png',
            21: 'bottles3.png',
            22: 'bottles2.png',
            23: 'bottles8.png',
            24: 'bottles2.png',
            25: 'bottles1.png',
            26: 'bottles5.png',
            27: 'bottles6.png',
            28: 'bottles7.png',
            29: 'bottles8.png',
            30: 'bottles2.png',
            31: 'bottles2.png',
        }

        assigned = 0
        skipped = 0

        # Process each listing without changing its other information
        for listing_id, filename in image_assignments.items():

            listing = Listing.objects.filter(id=listing_id).first()

            if not listing:
                self.stdout.write(
                    self.style.WARNING(
                        f'Listing {listing_id} not found.'
                    )
                )
                continue

            # Preserve photographs already uploaded by users
            if listing.image:
                skipped += 1
                continue

            source_image = source_folder / filename
            destination_image = destination_folder / filename

            # Check that the source photograph exists
            if not source_image.exists():
                self.stdout.write(
                    self.style.ERROR(
                        f'Missing image: {filename}'
                    )
                )
                continue

            # Copy the photograph into the normal listings folder
            shutil.copy2(source_image, destination_image)

            # Save the image path against the listing
            listing.image.name = f'listings/{filename}'
            listing.save(update_fields=['image'])

            assigned += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f'Assigned {filename} to: {listing.title}'
                )
            )

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'Completed: {assigned} images assigned, '
                f'{skipped} listings skipped.'
            )
        )