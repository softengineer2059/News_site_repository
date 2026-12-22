from django.shortcuts import render
from django.views.generic import ListView


def test1(request):
    return render(request, 'chat1.html')


def test2(request):
    return render(request, 'chat2.html')


def test3(request):
    return render(request, 'chat3.html')