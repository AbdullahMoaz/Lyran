from django.shortcuts import render, redirect, get_object_or_404, HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout as auth_logout, update_session_auth_hash
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import JsonResponse
from django.db import models
from django.core.paginator import Paginator
from .models import UserProfile, GeneratedContent
from .model_manager import model_manager
import json
import os
from datetime import datetime, timedelta
from django.utils import timezone

# Create your views here.
def index(request):
    if request.user.is_authenticated:
        # Redirect logged-in users to generate page
        return redirect('generate')
    
    return render(request, 'index.html')

def signup(request):
    if request.user.is_authenticated:
        return redirect('generate')
    
    if request.method == "POST":
        username = request.POST.get("username")
        fname = request.POST.get("fname")
        lname = request.POST.get("lname")
        email = request.POST.get("email")
        password = request.POST.get("password")
        cpassword = request.POST.get("cpassword")

        if password != cpassword:
            messages.error(request, "Passwords do not match")
            return redirect("signup")

        # username existance
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return redirect("signup")

        # email existnce
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return redirect("signup")

        try:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=fname,
                last_name=lname
            )
            
            UserProfile.objects.create(user=user)
            login(request, user)
            messages.success(request, 'Welcome to Lyran-AI!')
            return redirect('index')  # Redirect to home page instead of dashboard
            
        except Exception as e:
            messages.error(request, f"Error creating account: {str(e)}")
            return redirect("signup")
    
    return render(request, 'signup.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect('generate')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Check if user exists first
        user_exists = User.objects.filter(username=username).exists()
        if not user_exists:
            messages.error(request, 'No account found with this username')
            return render(request, 'login.html')
        
        # Authenticate using username
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, 'Welcome back to Lyran-AI!')
            return redirect('generate')
        else:
            messages.error(request, 'Invalid password')
            return render(request, 'login.html')
    
    return render(request, 'login.html')

@login_required
def logout(request):
    auth_logout(request)
    messages.success(request, "Logged out successfully")
    return redirect("index")

@login_required
def profile(request):
    # Get or create user profile
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    # Page through user's generated content
    all_content = GeneratedContent.objects.filter(user=request.user).order_by('-created_at')
    page_number = request.GET.get('page', 1)
    paginator = Paginator(all_content, 10)
    page_obj = paginator.get_page(page_number)
    
    # Use the profile's token tracking
    tokens_used = profile.tokens_used
    tokens_remaining = profile.tokens_remaining
    total_limit = 10000
    usage_percentage = profile.usage_percentage
    
    context = {
        'profile': profile,
        'user_content': page_obj.object_list,
        'page_obj': page_obj,
        'tokens_used': tokens_used,
        'tokens_remaining': tokens_remaining,
        'total_limit': total_limit,
        'usage_percentage': usage_percentage,
        'content_count': all_content.count(),
    }
    return render(request, 'profile.html', context)

@login_required
def settings(request):
    if request.method == "POST":
        full_name = request.POST.get("full_name")
        current_password = request.POST.get("current_password")
        new_password = request.POST.get("new_password")
        confirm_password = request.POST.get("confirm_password")
        
        # Update user profile
        user = request.user
        if full_name:
            name_parts = full_name.split(" ", 1)
            user.first_name = name_parts[0] if name_parts else ""
            user.last_name = name_parts[1] if len(name_parts) > 1 else ""

        password_updated = False
        if current_password or new_password or confirm_password:
            if not current_password:
                messages.error(request, "Current password is required to change your password.")
                return redirect("settings")
            if not user.check_password(current_password):
                messages.error(request, "Current password is incorrect.")
                return redirect("settings")
            if not new_password:
                messages.error(request, "Please enter a new password.")
                return redirect("settings")
            if new_password != confirm_password:
                messages.error(request, "New passwords do not match.")
                return redirect("settings")
            user.set_password(new_password)
            password_updated = True

        user.save()

        # Ensure profile exists
        UserProfile.objects.get_or_create(user=user)

        if password_updated:
            update_session_auth_hash(request, user)
            messages.success(request, "Profile and password updated successfully")
        else:
            messages.success(request, "Profile updated successfully")
        return redirect("settings")
    
    # Get user profile data
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    context = {
        'profile': profile
    }
    return render(request, 'settings.html', context)


@login_required
def generate(request):
    # Get user profile
    profile, created = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        movie_name = request.POST.get('movie_name', '').strip()
        movie_description = request.POST.get('movie_description', '').strip()
        sentiment = request.POST.get('sentiment', '').strip()

        # Validate inputs
        if not movie_name:
            return JsonResponse({
                'success': False,
                'message': 'Movie name cannot be empty.'
            })

        if not movie_description:
            return JsonResponse({
                'success': False,
                'message': 'Movie description cannot be empty.'
            })

        # Word count validation for description
        words = movie_description.split()
        word_count = len(words)
        if word_count < 12 or word_count > 40:
            return JsonResponse({
                'success': False,
                'message': 'Movie description must be between 12 and 40 words.'
            })

        if not sentiment or sentiment == 'default':
            return JsonResponse({
                'success': False,
                'message': 'Please select a review sentiment.'
            })

        # Use provided movie name as title
        movie_title = movie_name[:100]  # Limit to 100 characters

        tokens_needed = 30

        # Token check
        if profile.tokens_remaining < tokens_needed:
            return JsonResponse({
                'success': False,
                'message': f'Insufficient tokens. You need {tokens_needed} tokens but have {profile.tokens_remaining}.'
            })

        try:
            # Ensure model is loaded
            if model_manager.model is None:
                model_manager.load_model()

            # Build enhanced prompt with all three parameters
            enhanced_prompt = model_manager.build_review_prompt(
                movie_title=movie_title,
                movie_description=movie_description,
                sentiment=sentiment
            )

            # Generate review using enhanced prompt
            generated_text = model_manager.generate_text(
                prompt=enhanced_prompt,
                max_new_tokens=120,
                temperature=0.6
            )

            if isinstance(generated_text, str) and generated_text.startswith("[ERROR]:"):
                raise RuntimeError(generated_text)

            selected_content = {
                'output': generated_text,
                'tokens_used': tokens_needed
            }

        except Exception as e:
            print(f"AI generation failed: {str(e)}")
            return JsonResponse({
                'success': False,
                'message': 'AI generation failed. Please try again later.'
            })

        # Save content
        generated_content = GeneratedContent.objects.create(
            user=request.user,
            movie_title=movie_title,
            content=selected_content['output'],
            tokens_used=tokens_needed
        )

        # Update tokens
        profile.tokens_remaining = max(0, profile.tokens_remaining - tokens_needed)
        profile.save()

        return JsonResponse({
            'success': True,
            'content': {
                'id': generated_content.id,
                'output': selected_content['output'],
                'tokens_used': tokens_needed,
                'created_at': generated_content.created_at.isoformat()
            },
            'tokens_remaining': profile.tokens_remaining
        })

    # GET request
    user_content = GeneratedContent.objects.filter(
        user=request.user
    ).order_by('-created_at')[:5]

    context = {
        'user_content': user_content,
        'tokens_remaining': profile.tokens_remaining,
        'total_limit': 10000,
        'token_cost': 30
    }

    return render(request, 'generate.html', context)


def privacy(request):
    return render(request, 'privacy.html')

def terms(request):
    return render(request, 'terms.html')


@login_required
def view_content(request, id):
    content = get_object_or_404(GeneratedContent, id=id)
    return render(request, 'view_content.html', {'content': content})

@login_required
def delete_content(request, id):
    content = get_object_or_404(GeneratedContent, id=id)
    if content.user == request.user:
        content.delete()
        messages.success(request, "Review deleted successfully")
    return redirect("profile")
