
import cv2
import numpy as np

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .models import Item, PotentialMatch, Notification


def get_item_text(item):
    return " ".join([
        item.title or "",
        item.description or "",
        item.category or "",
        item.colour or "",
        item.location or ""
    ])


def get_image_similarity(item1, item2):
    """
    Compare two item images using OpenCV ORB feature matching.
    Returns a score between 0 and 1, or None if unavailable.
    """

    if not item1.image or not item2.image:
        return None

    try:
        item1.image.open('rb')
        image1_bytes = item1.image.read()
        item1.image.close()

        item2.image.open('rb')
        image2_bytes = item2.image.read()
        item2.image.close()

        image1 = cv2.imdecode(
            np.frombuffer(image1_bytes, np.uint8),
            cv2.IMREAD_GRAYSCALE
        )

        image2 = cv2.imdecode(
            np.frombuffer(image2_bytes, np.uint8),
            cv2.IMREAD_GRAYSCALE
        )

        if image1 is None or image2 is None:
            return None

        orb = cv2.ORB_create(nfeatures=1000)

        keypoints1, descriptors1 = orb.detectAndCompute(image1, None)
        keypoints2, descriptors2 = orb.detectAndCompute(image2, None)

        if descriptors1 is None or descriptors2 is None:
            return None

        matcher = cv2.BFMatcher(cv2.NORM_HAMMING)

        matches = matcher.knnMatch(
            descriptors1,
            descriptors2,
            k=2
        )

        good_matches = []

        for pair in matches:
            if len(pair) == 2:
                first, second = pair

                if first.distance < 0.75 * second.distance:
                    good_matches.append(first)

        total_features = min(
            len(descriptors1),
            len(descriptors2)
        )

        if total_features == 0:
            return None

        similarity = len(good_matches) / total_features

        return min(similarity, 1.0)

    except Exception:
        return None


def find_potential_matches(item):

    opposite_type = 'found' if item.item_type == 'lost' else 'lost'

    opposite_items = Item.objects.filter(
        item_type=opposite_type,
        approval_status='approved',
        status='open'
    ).exclude(
        id=item.id
    ).exclude(
        reported_by=item.reported_by
    )

    if not opposite_items.exists():
        return

    all_items = list(opposite_items)

    texts = [get_item_text(item)] + [
        get_item_text(other_item) for other_item in all_items
    ]

    vectorizer = TfidfVectorizer(stop_words='english')
    tfidf_matrix = vectorizer.fit_transform(texts)

    text_scores = cosine_similarity(
        tfidf_matrix[0:1],
        tfidf_matrix[1:]
    )[0]

    for other_item, text_score in zip(all_items, text_scores):

        image_score = get_image_similarity(item, other_item)

        # Combine text and image scores when both images are available
        if image_score is not None:
            final_score = (
                0.60 * float(text_score) +
                0.40 * image_score
            )
        else:
            # Preserve existing text-only matching
            final_score = float(text_score)

        if final_score < 0.25:
            continue

        lost_item = item if item.item_type == 'lost' else other_item
        found_item = item if item.item_type == 'found' else other_item

        match, created = PotentialMatch.objects.get_or_create(
            lost_item=lost_item,
            found_item=found_item,
            defaults={
                'similarity_score': final_score,
                'text_similarity_score': float(text_score),
                'image_similarity_score': image_score
            }
        )

        if created:

            users_to_notify = [
                lost_item.reported_by,
                found_item.reported_by
            ]

            for user in users_to_notify:

                if user.is_staff or user.is_superuser:
                    continue

                Notification.objects.create(
                    user=user,
                    match=match,
                    message=(
                        f"AI Match Found! Lost Item #{lost_item.id} "
                        f"({lost_item.title}) and Found Item "
                        f"#{found_item.id} ({found_item.title}). "
                        f"Similarity: {final_score * 100:.1f}%"
                    )
                )
