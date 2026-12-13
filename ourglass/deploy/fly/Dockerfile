FROM nginx:1.27-alpine
# only these two names are filled into the templates; nginx's own $variables are left alone
ENV NGINX_ENVSUBST_FILTER="^(MODAL_HOST|OURGLASS_GATE_KEY)$"
# both templates are rendered into /etc/nginx/conf.d when the machine starts. nginx loads conf.d/*.conf by itself;
# og_proxy.inc is not a .conf, so it is only read where default.conf includes it.
COPY default.conf.template /etc/nginx/templates/default.conf.template
COPY og_proxy.inc.template /etc/nginx/templates/og_proxy.inc.template
COPY site/ /srv/ourglass/
