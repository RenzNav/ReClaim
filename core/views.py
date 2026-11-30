from django.shortcuts import render
from django.shortcuts import get_object_or_404
from .models import Listing
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from .forms import ListingForm
from django.contrib.auth import login
from .forms import RegisterForm
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener
from io import BytesIO
from django.core.files.base import ContentFile
from django.core.exceptions import ValidationError
import os


# Enable Pillow to open HEIF and HEIC photographs
register_heif_opener()

# Validate and process uploaded listing photographs
def prepare_listing_image(uploaded_image):

    # Limit uploaded images to 5 MB
    if uploaded_image.size > 5 * 1024 * 1024:
        raise ValidationError("Image must be smaller than 5 MB.")

    try:
        # Open the uploaded photograph
        image = Image.open(uploaded_image)
        image_format = image.format

        # Only allow JPEG, PNG and HEIF photographs
        if image_format not in ['JPEG', 'PNG', 'HEIF']:
            raise ValidationError(
                "Only JPEG, PNG and HEIC/HEIF images are allowed."
            )

        image.load()

        # Correct the photograph's orientation
        image = ImageOps.exif_transpose(image)

        output = BytesIO()

        # Convert HEIF/HEIC photographs into standard JPEG
        if image_format == 'HEIF':
            image = image.convert('RGB')
            image.save(
                output,
                format='JPEG',
                quality=90,
                optimize=True
            )
            extension = '.jpg'

        elif image_format == 'JPEG':
            image = image.convert('RGB')
            image.save(
                output,
                format='JPEG',
                quality=90,
                optimize=True
            )
            extension = '.jpg'

        else:
            # Preserve PNG transparency where present
            image.save(
                output,
                format='PNG',
                optimize=True
            )
            extension = '.png'

        output.seek(0)

        # Create a clean filename for the processed image
        filename = os.path.splitext(
            os.path.basename(uploaded_image.name)
        )[0]

        return ContentFile(
            output.read(),
            name=filename + extension
        )

    except (UnidentifiedImageError, OSError, ValueError):
        raise ValidationError(
            "The uploaded file is not a valid supported image."
        )

    
def home(request):
    # Display all available listings on the home page
    listings = Listing.objects.filter(is_available=True)

    return render(request, 'core/home.html', {
        'listings': listings
    })


def browse(request):
    return render(request, 'core/browse.html')


@login_required
def create_listing(request):

    # Handle submitted listing information and photographs
    if request.method == 'POST':
        form = ListingForm(request.POST, request.FILES)

        if form.is_valid():

            uploaded_image = request.FILES.get('image')

            # Validate and process the uploaded photograph
            if uploaded_image:
                try:
                    processed_image = prepare_listing_image(uploaded_image)
                except ValidationError as error:
                    form.add_error('image', error)
                    processed_image = None
            else:
                processed_image = None

            if not form.errors:
                listing = form.save(commit=False)
                listing.donor = request.user

                if processed_image:
                    listing.image = processed_image

                listing.save()

                return redirect('home')

    else:
        # Display an empty listing form
        form = ListingForm()

    return render(request, 'core/create_listing.html', {
        'form': form
    })


def requests(request):
    return render(request, 'core/requests.html')


def register(request):
    # Handle submitted registration information
    if request.method == 'POST':
        form = RegisterForm(request.POST)

        if form.is_valid():
            # Create the new user account
            user = form.save()

            # Automatically log in the newly registered user
            login(request, user)

            return redirect('home')

    else:
        # Display an empty registration form
        form = RegisterForm()

    return render(request, 'core/register.html', {
        'form': form
    })


@login_required
def my_listings(request):
    # Retrieve only listings created by the logged-in user
    listings = Listing.objects.filter(
        donor=request.user
    ).order_by('-created_at')

    return render(request, 'core/my_listings.html', {
        'listings': listings
    })


@login_required
def edit_listing(request, listing_id):

    # Find the listing and verify ownership
    listing = get_object_or_404(
        Listing,
        id=listing_id,
        donor=request.user
    )

    if request.method == 'POST':

        # Include uploaded files when processing changes
        form = ListingForm(
            request.POST,
            request.FILES,
            instance=listing
        )

        if form.is_valid():

            uploaded_image = request.FILES.get('image')

            # Process a replacement photograph if provided
            if uploaded_image:
                try:
                    processed_image = prepare_listing_image(uploaded_image)
                except ValidationError as error:
                    form.add_error('image', error)
                    processed_image = None
            else:
                processed_image = None

            if not form.errors:
                updated_listing = form.save(commit=False)

                if processed_image:
                    updated_listing.image = processed_image

                updated_listing.save()

                return redirect('my_listings')

    else:
        # Display the listing's existing information
        form = ListingForm(instance=listing)

    return render(request, 'core/edit_listing.html', {
        'form': form,
        'listing': listing
    })


@login_required
def delete_listing(request, listing_id):
    # Find the listing and verify ownership
    listing = get_object_or_404(
        Listing,
        id=listing_id,
        donor=request.user
    )

    # Only delete the listing after form submission
    if request.method == 'POST':
        listing.delete()
        return redirect('my_listings')

    return render(request, 'core/delete_listing.html', {
        'listing': listing
    })
