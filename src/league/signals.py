from .models import Coach, Team, Player, GameWeek, Game, PlayerStat, Standing
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import models
from django.db.models import Q

@receiver(post_save, sender=User)
def create_coach_profile(sender, instance, created, **kwargs):
    if created:
        Coach.objects.create(user=instance)
 
# Automatically create a Standing record for each new Team        
@receiver(post_save, sender=Team)
def create_team_standing(sender, instance, created, **kwargs):
    if created:
        Standing.objects.create(team=instance)

#ensure only one GameWeek is marked as current at a time
@receiver(post_save, sender=GameWeek)
def set_single_current_week(sender, instance, **kwargs):
    if instance.is_current_week:
        GameWeek.objects.exclude(id=instance.id).update(is_current_week=False)
        
# Automatically create PlayerStat records for all players in a game when a new Game is created
@receiver(post_save, sender=Game)
def create_player_stats_for_game(sender, instance, created, **kwargs):
    if created:
        players = list(instance.home_team.players.all()) + list(instance.away_team.players.all())
        
        for player in players:
            PlayerStat.objects.get_or_create(player=player, game=instance)
            

# Update Standings after a Game is completed            
@receiver(post_save, sender=Game)
def update_standings_after_game(sender, instance, **kwargs):
    if instance.status == 'completed':
        for team in [instance.home_team, instance.away_team]:
            standing, _ = Standing.objects.get_or_create(team=team)

            games = Game.objects.filter(
                Q(home_team=team) | Q(away_team=team),
                status='completed'
            )

            standing.games_played = games.count()
            standing.wins = games.filter(winner=team).count()
            standing.losses = standing.games_played - standing.wins

            # Points calculation (only if you have scores)
            home_points = games.filter(home_team=team).aggregate(models.Sum('home_score'))['home_score__sum'] or 0
            away_points = games.filter(away_team=team).aggregate(models.Sum('away_score'))['away_score__sum'] or 0

            home_conceded = games.filter(home_team=team).aggregate(models.Sum('away_score'))['away_score__sum'] or 0
            away_conceded = games.filter(away_team=team).aggregate(models.Sum('home_score'))['home_score__sum'] or 0

            standing.points_for = home_points + away_points
            standing.points_against = home_conceded + away_conceded

            standing.save()
        
@receiver(post_save, sender=Player)
def handle_new_player(sender, instance, created, **kwargs):
    """
    Logic to run when a player is created. 
    (e.g., verifying roster limits or sending notifications)
    """
    if created:
        # Example: Log the creation or trigger a notification
        print(f"Signal: New player {instance.full_name} added to {instance.team.name}")