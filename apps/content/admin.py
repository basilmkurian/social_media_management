from django.contrib import admin

from apps.content.models import Post, PostMedia, PostVariant

admin.site.register(Post)
admin.site.register(PostVariant)
admin.site.register(PostMedia)
