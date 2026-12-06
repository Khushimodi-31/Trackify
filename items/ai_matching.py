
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

    scores = cosine_similarity(
        tfidf_matrix[0:1],
        tfidf_matrix[1:]
    )[0]

    for other_item, score in zip(all_items, scores):

        if score < 0.25:
            continue

        lost_item = item if item.item_type == 'lost' else other_item
        found_item = item if item.item_type == 'found' else other_item

        match, created = PotentialMatch.objects.get_or_create(
            lost_item=lost_item,
            found_item=found_item,
            defaults={'similarity_score': float(score)}
        )

        if created:

            # Notify only student accounts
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
                        f"Similarity: {score * 100:.1f}%"
                )
            )
