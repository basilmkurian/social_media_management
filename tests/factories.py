import factory
from django.contrib.auth import get_user_model

from apps.accounts.models import Platform, PlatformAccount
from apps.content.models import Post, PostVariant

User = get_user_model()


class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User

    email = factory.Sequence(lambda n: f'user{n}@example.com')
    username = factory.Sequence(lambda n: f'user{n}')
    display_name = factory.Faker('name')
    is_verified = False
    is_active = True

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        password = kwargs.pop('password', 'TestPass1!')
        is_verified = kwargs.pop('is_verified', False)
        user = User.objects.create_user(password=password, **kwargs)
        if is_verified:
            user.is_verified = True
            user.save(update_fields=['is_verified'])
        return user


class PlatformAccountFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PlatformAccount

    user = factory.SubFactory(UserFactory, is_verified=True)
    platform = factory.LazyFunction(
        lambda: Platform.objects.get_or_create(
            slug='twitter', defaults={'name': 'Twitter / X', 'is_active': True}
        )[0]
    )
    account_handle = factory.Sequence(lambda n: f'@handle{n}')
    account_id = factory.Sequence(lambda n: f'twitter_id_{n}')

    @factory.lazy_attribute
    def access_token(self):
        return 'test_access_token'

    @factory.lazy_attribute
    def refresh_token(self):
        return 'test_refresh_token'


class PostFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Post

    user = factory.SubFactory(UserFactory, is_verified=True)
    title = factory.Faker('sentence', nb_words=4)
    status = 'draft'
    content_type = 'text'


class PostVariantFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = PostVariant

    post = factory.SubFactory(PostFactory)
    platform = factory.LazyFunction(
        lambda: Platform.objects.get_or_create(
            slug='twitter', defaults={'name': 'Twitter / X', 'is_active': True}
        )[0]
    )
    content = factory.Faker('text', max_nb_chars=200)
