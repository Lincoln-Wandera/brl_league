from django.contrib import admin
from .models import Season, Coach, Team, Player, GameWeek, Game, PlayerStat, Standing, News, Highlight

@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_date', 'end_date', 'is_active')
    list_filter = ('is_active',)
    search_fields = ('name',)

@admin.register(Coach)
class CoachAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'team', 'phone', 'is_approved', 'has_paid')
    search_fields = ('first_name', 'last_name', 'team__name')
    list_filter = ('is_approved', 'has_paid')

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'abbreviation', 'team_colors')
    search_fields = ('name', 'abbreviation')

@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'team', 'jersey_number', 'position', 'height_feet')
    list_filter = ('team', 'position')
    search_fields = ('first_name', 'last_name', 'team__name', 'jersey_number')

@admin.register(GameWeek)
class GameWeekAdmin(admin.ModelAdmin):
    list_display = ('week_number', 'name', 'is_current_week', 'is_completed', 'is_upcoming')
    list_filter = ('is_current_week', 'is_completed', 'is_upcoming')
    search_fields = ('name',)

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('home_team', 'away_team', 'game_date', 'venue', 'winner')
    list_filter = ('game_date', 'home_team', 'away_team', 'winner')
    search_fields = ('home_team__name', 'away_team__name', 'venue')

@admin.register(PlayerStat)
class PlayerStatAdmin(admin.ModelAdmin):
    list_display = ('player', 'game', 'minutes_played', 'points', 'assists', 'rebounds_display')
    search_fields = ('player__first_name', 'player__last_name', 'game__id')

    def rebounds_display(self, obj):
        return obj.total_rebounds
    rebounds_display.short_description = 'Total Rebounds'

@admin.register(Standing)
class StandingAdmin(admin.ModelAdmin):
    list_display = ('team', 'season_year', 'wins', 'losses', 'games_played', 'points_for', 'points_against')
    list_filter = ('season_year',)
    search_fields = ('team__name',)
    

@admin.register(Highlight)
class HighlightAdmin(admin.ModelAdmin):
    list_display = ('title', 'game', 'created_at')
    search_fields = ('title', 'game__id')
    
@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'is_featured', 'is_published', 'author', 'created_at') 
    list_filter = ('category', 'is_featured', 'is_published', 'created_at')
    search_fields = ('title', 'content', 'author__username') 
    list_editable = ('is_featured', 'is_published') 
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('News Content', {
            'fields': ('title', 'content', 'image')
        }),
        ('Classification', {
            'fields': ('category', 'is_featured', 'is_published')
        }),
        ('Author Info', {
            'fields': ('author',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
