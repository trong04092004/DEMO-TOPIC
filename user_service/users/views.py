from django.shortcuts import render, redirect
from .models import User
def index(request):
    return render(request, "users/index.html")
def user_list(request):

    users = User.objects.all()

    return render(request, "users/user_list.html", {"users": users})


def create_user(request):

    if request.method == "POST":

        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")

        User.objects.create(
            username=username,
            email=email,
            password=password
        )

        return redirect("/users/")

    return render(request, "users/create_user.html")