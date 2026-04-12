from django.db import models
from django.contrib.auth.models import User
from cloudinary.models import CloudinaryField

class Season(models.Model): 
    name = models.CharField(max_length=50, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-start_date']
    
    def __str__(self):
        return f"{self.name}"
    
class Coach(models.Model):
    user = models.OneToOneField( User, on_delete=models.CASCADE, related_name='coach', null=True, blank=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=20, blank=True)
    team = models.OneToOneField('Team', on_delete=models.SET_NULL, null=True, blank=True, related_name='coach')
    is_approved = models.BooleanField(default=False)
    has_paid = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
class Team(models.Model):
    name = models.CharField(max_length=100, unique=True)
    abbreviation = models.CharField(max_length=10, blank=True)
    logo = CloudinaryField('image', folder='teams_logo/', blank=True, null=True)
    team_colors = models.CharField(max_length=100, blank=True)
    
    class Meta:
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.abbreviation})"
    
    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('team-detail', args=[str(self.id)])
    
class Player(models.Model):
    POSITION_CHOICES = [
        ('PG', 'Point Guard'),
        ('SG', 'Shooting Guard'),
        ('SF', 'Small Forward'),
        ('PF', 'Power Forward'),
        ('C', 'Center'),
    ]
    photo= CloudinaryField('image', folder='player_photos/', blank=True, null=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    jersey_number = models.IntegerField()
    position = models.CharField(max_length=2, choices=POSITION_CHOICES)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='players')
    height_feet = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['team', 'jersey_number']
        unique_together = ['team', 'jersey_number']
    
    def __str__(self):
        return f"#{self.jersey_number} {self.first_name} {self.last_name}"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('player-detail', args=[str(self.id)])
    
class GameWeek(models.Model):
    week_number = models.IntegerField()
    name = models.CharField(max_length=100, blank=True, help_text="e.g., Week 1: Opening Week")
    is_current_week = models.BooleanField(default=False)
    is_completed = models.BooleanField(default=False)
    is_upcoming = models.BooleanField(default=False) 
    class Meta:
        ordering = ['week_number']
    
    def __str__(self):
        return f"Week {self.week_number}"
    
class Game(models.Model):
    GAME_STATUS = [
        ('scheduled', 'Scheduled'),
        ('live', 'Live'),
        ('completed', 'Completed'),
        ('postponed', 'Postponed'),
        ('cancelled', 'Cancelled'),
    ]
    status = models.CharField(max_length=20, choices=GAME_STATUS, default='scheduled')
    game_week = models.ForeignKey(GameWeek,on_delete=models.SET_NULL,null=True,blank=True,related_name='games')
    home_team = models.ForeignKey(Team,on_delete=models.CASCADE,related_name='home_games')
    home_score = models.IntegerField(null=True, blank=True)
    away_team = models.ForeignKey(Team,on_delete=models.CASCADE,related_name='away_games')
    away_score = models.IntegerField(null=True, blank=True)
    winner = models.ForeignKey(Team,on_delete=models.SET_NULL,null=True,blank=True,related_name='games_won')
    game_date = models.DateTimeField()
    venue = models.CharField(max_length=201)
    
    class Meta:
        ordering = ['-game_date']
    
    def __str__(self):
        return f"{self.home_team.abbreviation} vs {self.away_team.abbreviation} - {self.game_date.strftime('%Y-%m-%d')}"
    
    def save(self, *args, **kwargs):
        # determine winner if game is completed and scores are available
        if self.status == 'completed' and self.home_score is not None and self.away_score is not None:
            if self.home_score > self.away_score:
                self.winner = self.home_team
            elif self.away_score > self.home_score:
                self.winner = self.away_team
            else:
                self.winner = None 
        super().save(*args, **kwargs)
    
    @property
    def score_display(self):
        if self.home_score is not None:
            return f"{self.home_score} - {self.away_score}"
        return "VS"
    
class PlayerStat(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE,related_name='stats')
    game = models.ForeignKey(Game,on_delete=models.CASCADE, related_name='player_stats')

    minutes_played = models.IntegerField(default=0, help_text="Minutes played")
    
    points = models.IntegerField(default=0)
    field_goals_made = models.IntegerField(default=0)
    three_points_attempted = models.IntegerField(default=0)
    free_throws_made = models.IntegerField(default=0)
    total_rebounds = models.IntegerField(default=0)
    
    assists = models.IntegerField(default=0)
    steals = models.IntegerField(default=0)
    blocks = models.IntegerField(default=0)
    turnovers = models.IntegerField(default=0)
    
    fouls = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['player', 'game']
        verbose_name_plural = "player stats"
    
    def __str__(self):
        return f"{self.player.full_name} - Game {self.game.id}"
    
    @property
    def field_goal_percentage(self):
        if self.field_goals_attempted > 0:
            return round((self.field_goals_made / self.field_goals_attempted) * 100, 1)
        return 0
    
    @property
    def three_point_percentage(self):
        if self.three_points_attempted > 0:
            return round((self.three_points_made / self.three_points_attempted) * 100, 1)
        return 0
    
    @property
    def free_throw_percentage(self):
        if self.free_throws_attempted > 0:
            return round((self.free_throws_made / self.free_throws_attempted) * 100, 1)
        return 0
    
class Standing(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='standings')  
    games_played = models.IntegerField(default=0)
    wins = models.IntegerField(default=0)
    losses = models.IntegerField(default=0)
    winning_percentage = models.DecimalField(max_digits=4, decimal_places=3, default=0.000)
    games_behind = models.FloatField(default=0)
     # Points
    points_for = models.IntegerField(default=0)
    points_against = models.IntegerField(default=0)
    point_differential = models.IntegerField(default=0)
    
    # Season context
    season_year = models.CharField(max_length=9, default="2024-2025")
    
    class Meta:
        ordering = ['-wins', 'losses']
        verbose_name_plural = "standings"
        unique_together = ['team', 'season_year']
    
    def __str__(self):
        return f"{self.team.name}: {self.wins}-{self.losses}"
    
    def save(self, *args, **kwargs):
            if self.games_played > 0:
                # Simple division: wins / games played
                self.winning_percentage = self.wins / self.games_played
            else:
                self.winning_percentage = 0
            
            self.point_differential = self.points_for - self.points_against
            super().save(*args, **kwargs)
    
class News(models.Model):
    CATEGORY_CHOICES = [
        ('top', 'Top Story'),
        ('latest', 'Latest'),
        ('ranking', 'Ranking'),
        ('general', 'General'),
    ]
    title = models.CharField(max_length=200)
    content = models.TextField()
    image = CloudinaryField('image',folder='news_images/', blank=True, null=True)
    
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='general')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    is_published = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "News"

    def __str__(self):
        return self.title
    
class Highlight(models.Model):
    title = models.CharField(max_length=200)
    
    game = models.ForeignKey('Game', on_delete=models.CASCADE, related_name='highlights')
    
    video = CloudinaryField('video',folder='highlights/', blank=True, null=True)
    
    thumbnail = CloudinaryField('image',folder='highlight_thumbnails/', blank=True, null=True)
    
    description = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title  