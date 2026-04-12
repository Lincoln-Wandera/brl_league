from urllib import request
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.shortcuts import get_object_or_404, render, redirect
from django.http import HttpResponse
from django.db.models import Q, Sum, Avg, Count
from league.models import Game, News, Player, PlayerStat, Team, Standing, GameWeek, Coach, Highlight
from .forms import Regform, TeamForm, PlayerForm
from django.db import transaction


def coach_register(request):
    if request.method == 'POST':
        form = Regform(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    
                    user = User.objects.create_user(
                        username=form.cleaned_data['username'],
                        email=form.cleaned_data['email'],
                        password=form.cleaned_data['password']
                    )
                    
                   
                    coach = user.coach 
                    coach.first_name = form.cleaned_data['first_name']
                    coach.last_name = form.cleaned_data['last_name']
                    coach.phone = form.cleaned_data['phone']
                    coach.team = form.cleaned_data['team']
                    coach.save()
                
                messages.success(request, "Account created! You can now log in.")
                return redirect('login')
                
            except Exception as e:
                messages.error(request, f"Registration error: {e}")
        
    else:
        form = Regform()
    return render(request, 'account/register.html', {'form': form})

def login_coach(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if not hasattr(user, 'coach'):
                return render(request, 'login.html', {'error': 'Not a coach account'})

            coach = user.coach

            if not coach.is_approved:
                return render(request, 'account/login.html', {'error': 'Waiting for admin approval'})

            #if not coach.has_paid:
                #login(request, user)
                #return redirect('payment_page')

            login(request, user)
            return redirect('coach_dashboard')

        else:
            return render(request, 'account/login.html', {'error': 'Invalid credentials'})

    return render(request, 'account/login.html')  
    
@login_required
def coach_dashboard(request):
    coach = getattr(request.user, 'coach', None)
    if not coach:
        return redirect('login')
    if not coach.is_approved:
        return render(request, 'account/pending.html')  # waiting page

    if not coach.has_paid:
        return redirect('payment_page')

    team = coach.team
    players = team.players.all() if team else Player.objects.none()
    
    stats = {
        'total_players': players.count(),
        'wins': 0,
        'losses': 0,
        'upcoming': 0
    }

    if team:
        # Get Standings
        standing = team.standings.first()
        if standing:
            stats['wins'] = standing.wins
            stats['losses'] = standing.losses
        
        # Get Upcoming Games
        from django.db.models import Q
        from .models import Game
        stats['upcoming'] = Game.objects.filter(
            Q(home_team=team) | Q(away_team=team),
            status__in=['scheduled', 'live']
        ).count()

        # Get Recent Games needing Stats
        recent_games = Game.objects.filter(
            Q(home_team=team) | Q(away_team=team),
            status='completed'
        ).order_by('-game_date')[:3]
    else:
        recent_games = []

    return render(request, 'account/coachdashboard.html', {
        'coach': coach,
        'team': team,
        'players': players,
        'stats': stats,
        'recent_games': recent_games
    })

@login_required
def create_team(request):
    coach = request.user.coach
    if request.method == 'POST':
        form = TeamForm(request.POST, request.FILES)
        if form.is_valid():
            team = form.save()
            # Link the team to the coach
            coach.team = team
            coach.save()
            return redirect('coach_dashboard')
    else:
        form = TeamForm()
    return render(request, 'account/team.html', {'form': form})

@login_required
def add_player(request):
    try:
        coach = request.user.coach
        team = coach.team
    except AttributeError:
        return render(request, 'errors/403.html', {'message': 'Coach profile not found.'})

    if not team:
        messages.warning(request, "Step 1: Create your team before adding players!")
        return redirect('create_team') 

    if request.method == 'POST':
        # 3. Pass request.FILES for the 'photo' field
        form = PlayerForm(request.POST, request.FILES)
        if form.is_valid():
            player = form.save(commit=False)
            player.team = team  # Automatically link player to the coach's team
            player.save()
            
            messages.success(request, f"{player.first_name} {player.last_name} added to the roster!")
            return redirect('coach_dashboard')
    else:
        form = PlayerForm()
        
    return render(request, 'account/addplayer.html', {
        'form': form,
        'team': team
    })

@login_required
def delete_player(request, player_id):
    coach = getattr(request.user, 'coach', None)
    if not coach or not coach.team:
        messages.error(request, "You must be assigned to a team to manage players.")
        return redirect('coach_dashboard')

    player = get_object_or_404(Player, id=player_id, team=coach.team)
    
    if request.method == 'POST':
        player_name = f"{player.first_name} {player.last_name}"
        player.delete()
        
        messages.success(request, f"Player {player_name} removed successfully.")
        return redirect('roster')
        
    return render(request, 'account/confirm_delete.html', {'player': player})

@login_required
def edit_player(request, player_id):
    # Ensure player belongs to the coach's team
    player = get_object_or_404(Player, id=player_id, team=request.user.coach.team)
    
    if request.method == 'POST':
        # Pass instance=player so Django updates the existing record instead of creating a new one
        form = PlayerForm(request.POST, request.FILES, instance=player)
        if form.is_valid():
            form.save()
            messages.success(request, f"Profile for {player.full_name} updated.")
            return redirect('manage_roster')
    else:
        form = PlayerForm(instance=player)
        
    return render(request, 'account/editplayer.html', {'form': form, 'player': player})

@login_required
def add_game_stats(request, game_id):
    game = get_object_or_404(Game, id=game_id)
    coach = request.user.coach
    team = coach.team
    players = team.players.all().order_by('jersey_number')

    if request.method == 'POST':
        for player in players:
            def get_val(key):
                val = request.POST.get(f'{key}_{player.id}', '0')
                return int(val) if val.isdigit() else 0
            PlayerStat.objects.update_or_create(
                game=game,
                player=player,
                defaults={
                    'points': get_val('pts'),
                    'rebounds': get_val('reb'),
                    'assists': get_val('ast'),
                    'steals': get_val('stl'),
                    'blocks': get_val('blk'),
                    'turnovers': get_val('tov')
                }
            )
        
        messages.success(request, f"Stats for {game} saved!")
        return redirect('coach_dashboard')

    return render(request, 'account/addstats.html', {'game': game, 'players': players})

@login_required
def manage_roster(request):
    coach = getattr(request.user, 'coach', None)
    if not coach or not coach.team:
        messages.warning(request, "You need to create a team before managing a roster.")
        return redirect('create_team')
    players = Player.objects.filter(team=coach.team).order_by('jersey_number')
    
    return render(request, 'account/roster.html', {
        'players': players,
        'team': coach.team
    })
    
@login_required
def coach_schedule(request):
    coach = request.user.coach
    team = coach.team

    if not team:
        messages.warning(request, "You must create a team to view a schedule.")
        return redirect('create_team')

   #filter games where the coach's team is either home or away, and order by date
    games = Game.objects.filter(
        Q(home_team=team) | Q(away_team=team)
    ).select_related('game_week', 'home_team', 'away_team').order_by('game_date')

    return render(request, 'account/schedule.html', {
        'games': games,
        'team': team
    })


def highlight_page(request):
    return render(request, 'views/highlight.html', {"name": "highlight_page"})

def news_page(request):
    featured_news = News.objects.first()
    news_list = News.objects.all()[1:10]
    top_stories = News.objects.all()[:5]
    rankings = News.objects.all()[5:10]

    return render(request, 'views/news.html', {
        'featured_news': featured_news,
        'news_list': news_list,
        'top_stories': top_stories,
        'rankings': rankings
    })


    
def players_list(request):
    players = Player.objects.all().select_related('team')
    
    # Filtering Logic
    team_id = request.GET.get('team')
    pos = request.GET.get('position')
    search = request.GET.get('search')

    if team_id:
        players = players.filter(team_id=team_id)
    if pos:
        players = players.filter(position=pos)
    if search:
        players = players.filter(
            Q(first_name__icontains=search) | Q(last_name__icontains=search)
        )

    context = {
        'players': players,
        'teams': Team.objects.all(),
        'position_choices': Player.POSITION_CHOICES, # Pass the choices model
    }
    return render(request, 'views/players.html', context)

def teams_list(request):
    teams = Team.objects.all()
    sidebar_news = News.objects.filter(is_published=True)[:5] 
    
    context = {
        'teams': teams,
        'sidebar_news': sidebar_news,
    }
    return render(request, 'views/teams.html', context)

def standings_view(request):
    # Fetch standings ordered by Wins (as defined in your Meta class)
    standings = Standing.objects.all().select_related('team')
    
    # Keep the news sidebar consistent
    sidebar_news = News.objects.filter(is_published=True)[:5]
    
    return render(request, 'views/standings.html', {
        'standings': standings,
        'sidebar_news': sidebar_news
    })
    
def stats_view(request):
    # Player Leaders - Top 5 for each category
    def get_leaders(field):
        return Player.objects.annotate(stat_val=Sum(f'stats__{field}'))\
                             .filter(stat_val__gt=0).order_by('-stat_val')[:5]

    context = {
        'pts_leaders': get_leaders('points'),
        'reb_leaders': get_leaders('total_rebounds'),
        'ast_leaders': get_leaders('assists'),
        'blk_leaders': get_leaders('blocks'),
        'stl_leaders': get_leaders('steals'),
        'to_leaders': get_leaders('turnovers'),
        # Team Leaders for Sidebar (from Standings model)
        'team_pts': Standing.objects.all().order_by('-points_for')[:3],
        'team_diff': Standing.objects.all().order_by('-point_differential')[:3],
    }
    return render(request, 'views/stats.html', context)

def schedule_view(request):
    all_weeks = GameWeek.objects.all()

    week_id = request.GET.get('week')
    if week_id:
        selected_week = GameWeek.objects.get(id=week_id)
    else:
        selected_week = GameWeek.objects.filter(is_current_week=True).first() or all_weeks.first()

    games = selected_week.games.all().order_by('game_date')

    return render(request, 'views/schedule.html', {
        'all_weeks': all_weeks,
        'selected_week': selected_week,
        'games': games
    })

def latest_results_redirect(request):

    current_week = GameWeek.objects.filter(is_current_week=True).first()
    if not current_week:
        current_week = GameWeek.objects.first()
        
    if current_week:
        return redirect('results_view', week_id=current_week.id)
    else:
        return render(request, 'views/results.html', {'results': None})
    
def results_view(request, week_id):
    game_week = get_object_or_404(GameWeek, id=week_id)
    all_weeks = GameWeek.objects.all().order_by('week_number')
    
    results = Game.objects.filter(game_week=game_week, status='completed').select_related('home_team', 'away_team').order_by('-game_date')
    
    for game in results:

        game.away_leader = game.player_stats.filter(player__team_id=game.away_team.id).select_related('player').order_by('-points').first()

        game.home_leader = game.player_stats.filter(player__team_id=game.home_team.id).select_related('player').order_by('-points').first()
    
    return render(request, 'views/results.html', {
        'results': results,
        'game_week': game_week,
        'all_weeks': all_weeks  
    })
    
def highlights_list(request):
    highlights = Highlight.objects.all().select_related('game', 'game__home_team', 'game__away_team')
    
    return render(request, 'views/highlights.html', {
        'highlights': highlights
    })

def team_schedule(request, team_id):
    team = get_object_or_404(Team, id=team_id)
    
    games = Game.objects.filter(
        Q(home_team=team) | Q(away_team=team)
    ).select_related('game_week', 'home_team', 'away_team').order_by('game_date')

    return render(request, 'views/team_schedule.html', {
        'team': team,
        'games': games
    })

def player_stats_list(request):
    stats = PlayerStat.objects.values(
        'player__first_name', 
        'player__last_name', 
        'player__team__name',
        'player__position'
    ).annotate(
        total_points=Sum('points'),
        total_rebounds=Sum('total_rebounds'),
        total_assists=Sum('assists'),
        total_steals=Sum('steals'),
        total_blocks=Sum('blocks'),
        games_played=Sum('player') 
    ).order_by('-total_points')

    return render(request, 'views/player_stats.html', {'stats': stats})