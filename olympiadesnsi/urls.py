from django.contrib import admin
from django.urls import include, path
from login.views import custom_logout
from olympiadesnsi.views import diagnostic_client
from olympiadesnsi.referencement import robots_txt, sitemap_xml

handler400 = "olympiadesnsi.views.erreur_400"
handler403 = "olympiadesnsi.views.erreur_403"
handler404 = "olympiadesnsi.views.erreur_404"
handler500 = "olympiadesnsi.views.erreur_500"
urlpatterns = [
    path("robots.txt", robots_txt, name="robots_txt"),
    path("sitemap.xml", sitemap_xml, name="sitemap_xml"),
    path("diagnostic/", diagnostic_client, name="diagnostic_client"),
    # Django admin
    path("admin/", admin.site.urls),

    # CAPTCHA en cas d'erreur répétée de mot de passe
    path("captcha/", include("captcha.urls")),

    # Applications internes
    path("", include("accueil.urls"), name="accueil"),
    path("login/", include("login.urls")),
    path("logout/", custom_logout, name="logout"),
    path("intranet/", include("intranet.urls")),
    path("epreuve/", include("epreuve.urls")),
    path("inscription/", include("inscription.urls")),
]
