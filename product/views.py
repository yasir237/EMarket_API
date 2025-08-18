from django.shortcuts import render, get_object_or_404
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from .models import Product, Review
from .serializers import ProductSerializer
from .filtters import ProductsFilter
from rest_framework.pagination import PageNumberPagination
from django.contrib.auth.models import User
from rest_framework.permissions import IsAuthenticated
from django.db.models import Avg


@api_view(["GET"])
def get_all_product(request):
    filterset = ProductsFilter(
        request.GET, queryset=Product.objects.all().order_by("id")
    )
    count = filterset.qs.count()
    resPage = 12
    if resPage > count:
        total_page_count = 1
    else:
        total_page_count = int(count / resPage)
    paginator = PageNumberPagination()
    paginator.page_size = resPage

    queryset = paginator.paginate_queryset(filterset.qs, request)

    serializer = ProductSerializer(queryset, many=True)
    return Response(
        {
            "products": serializer.data,
            "per page": resPage,
            "count": count,
            "page count": total_page_count,
        }
    )


@api_view(["GET"])
def get_by_id_all_product(request, pk):
    product = get_object_or_404(Product, id=pk)
    serializer = ProductSerializer(product, many=False)
    return Response({"product": serializer.data})


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def new_product(request):
    data = request.data
    serializer = ProductSerializer(data=data)

    if not serializer.is_valid():
        return Response(serializer.errors)

    product = Product.objects.create(**data, user=request.user)
    res = ProductSerializer(product, many=False)
    return Response({"product": res.data})


@api_view(["PUT"])
@permission_classes([IsAuthenticated])
def update_product(request, pk):
    data = request.data
    serializer = ProductSerializer(data=data)

    if not serializer.is_valid():
        return Response(serializer.errors)

    product = get_object_or_404(Product, id=pk)

    if product.user != request.user:
        return Response(
            {"error": "Sorry, you can not update this product"},
            status=status.HTTP_403_FORBIDDEN,
        )

    product.name = data["name"]
    product.description = data["description"]
    product.price = data["price"]
    product.brand = data["brand"]
    product.category = data["category"]
    product.ratings = data["ratings"]
    product.stock = data["stock"]

    product.save()

    res = ProductSerializer(product, many=False)
    return Response({"product": res.data})


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def delete_product(request, pk):
    data = request.data
    serializer = ProductSerializer(data=data)

    if not serializer.is_valid():
        return Response(serializer.errors)

    product = get_object_or_404(Product, id=pk)

    if product.user != request.user:
        return Response(
            {"error": "Sorry, you can not delete this product"},
            status=status.HTTP_403_FORBIDDEN,
        )

    product.delete()
    return Response({"details": "Delte action is done!"}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def create_review(request, pk):
    user = request.user
    data = request.data
    product = get_object_or_404(Product, id=pk)

    review = product.reviews.filter(user=user)

    if data["rating"] is None:
        return Response(
            {"error": "Rating is required"}, status=status.HTTP_400_BAD_REQUEST
        )

    if data["rating"] <= 0 or data["rating"] > 10:
        return Response(
            {"error": "Please select between 1 to 10 only"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    elif review.exists():
        new_review = {"rating": data["rating"], "comment": data["comment"]}
        review.update(**new_review)
        rating = product.reviews.aggregate(avg_ratings=Avg("rating"))
        product.ratings = rating["avg_ratings"]
        product.save()

        return Response({"details": "Product review updated"})

    else:
        Review.objects.create(
            user=user, product=product, rating=data["rating"], comment=data["comment"]
        )
        rating = product.reviews.aggregate(avg_ratings=Avg("rating"))
        product.ratings = rating["avg_ratings"]
        product.save()

        return Response({"details": "Product review created"})


@api_view(["DELETE"])
@permission_classes([IsAuthenticated])
def delete_review(request, pk):
    user = request.user
    product = get_object_or_404(Product, id=pk)

    review = product.reviews.filter(user=user)

    if review.exists():
        review.delete()
        rating = product.reviews.aggregate(avg_ratings=Avg("rating"))
        if rating["avg_ratings"] is None:
            rating["avg_ratings"] = 0
            product.ratings = rating["avg_ratings"]
            product.save()
            return Response({"details": "Product review deleted"})

    else:
        return Response({"error": "Review not found"}, status=status.HTTP_404_NOT_FOUND)
