from django.shortcuts import render
from apps.users.generic import *
from django.db.models import Count, Q, Prefetch
from django.apps import apps
from apps.publicaciones.views import (
	UpdatePublicacionView,
	CreatePublicacionView,
	archivo_form_inline_view
)
from django.urls import reverse_lazy
from django.http import HttpResponse
from django.apps import apps
from openpyxl import Workbook
from .forms import *
# Create your views here.

class ControlMaestrosListView(ListSearchView):
	model = apps.get_model('tipos', 'TipoMaestro')
	ordering = ['-id']
	paginate_by = 10
	template_name = "controlm/publicacion_controlm.html"
	fields_search = ['id', 'nombre']
	def get_queryset(self):
		return super().get_queryset().filter(user=self.request.user)

class ControlTipoListView(ListSearchView):
	model = apps.get_model('tipos', 'Tipo')
	ordering = ['-id']
	paginate_by = 10
	template_name = "controltipo/controltipo_tipo.html"
	fields_search = ['id', 'nombre']
	def get_queryset(self):
		return super().get_queryset().annotate(
			total_p=Count('publicacion', filter=Q(publicacion__estado='p')),
			total_np=Count('publicacion', filter=~Q(publicacion__estado='p'))
		).filter(
			tipomaestro__id=self.kwargs['pk'] , 
			tipomaestro__user=self.request.user,
		)

class ControlPublicacionListView(ListSearchView):
	model =  apps.get_model('publicaciones', 'Publicacion')
	ordering = ['-id']
	paginate_by = 10
	template_name = "controlp/controlp_list.html"
	fields_search = ['id', 'titulo', 'resumen']
	def get_queryset(self):
		return super().get_queryset().filter(
			tipo__id=self.kwargs['pk'] , 
			tipo__tipomaestro__user=self.request.user,
		)

class ControlUpdatePublicacionView(UpdatePublicacionView):
	success_url = 'controlm:control_archivos_inline'
	form_class  = PublicacionForm
	def get_form_kwargs(self):
		kwargs = super().get_form_kwargs()
		kwargs['user'] = self.request.user
		return kwargs
	def get_object(self, query=None):
		return self.model.objects.filter(id=self.kwargs['pk'], tipo__tipomaestro__user=self.request.user).distinct()[0]

class ControlCreatePublicacionView(CreatePublicacionView):
	success_url = 'controlm:control_archivos_inline'
	form_class = PublicacionForm
	def get_form_kwargs(self):
		kwargs = super().get_form_kwargs()
		kwargs['user'] = self.request.user
		return kwargs

def control_archivo_form_inline_view(request, *args, **kwargs):
	res = apps.get_model('publicaciones','Publicacion').objects.filter(id=kwargs['pk'], tipo__tipomaestro__user=request.user).distinct()
	if(len(res)!=0):
		res = res[0]
	kwargs['success_url'] = reverse_lazy('controlm:controlpublicacion_list', kwargs={'pk':res.tipo.filter(tipomaestro__user=request.user)[0].pk})
	return archivo_form_inline_view(request, *args, **kwargs)

def reporte_tipo(request, pk):
	tipomaestro = apps.get_model('tipos', 'TipoMaestro').objects.get(id=pk)

	publicaciones = apps.get_model('publicaciones', 'Publicacion').objects.filter(
		tipo__tipomaestro__id=pk
	).order_by('id')
	
	c_tipos = apps.get_model('publicaciones','Publicacion').objects.filter(
		tipo__tipomaestro__pk=pk
	).values(
		'tipo__nombre'
	).annotate(
		conteo=Count('tipo__nombre')
	)

	e_publicaciones =  apps.get_model('publicaciones','Publicacion').objects.filter(
		tipo__tipomaestro__pk=pk
	).values(
		'estado'
	).annotate(
		conteo=Count('estado')
	)

	wb = Workbook()
	ws = wb.active
	ws.title = 'Publicaiones'

	row = 2

	for u in publicaciones:
		ws.cell(row=row, column=1).value = u.id
		ws.cell(row=row, column=2).value = u.titulo
		ws.cell(row=row, column=3).value = u.p_anio
		ws.cell(row=row, column=4).value = u.estado

		row += 1

	ws1 = wb.create_sheet("Catidad Tipos")

	row = 2

	for u in c_tipos:
		ws1.cell(row=row, column=1).value = u['tipo__nombre']
		ws1.cell(row=row, column=2).value = u['conteo']

		row += 1

	ws2 = wb.create_sheet("C. Estado Publicaciones")

	row = 2

	for u in e_publicaciones:
		ws2.cell(row=row, column=1).value = u['estado']
		ws2.cell(row=row, column=2).value = u['conteo']

		row += 1

	response = HttpResponse(content_type="application/ms-excel")
	response["Content-Disposition"] = f'attachment; filename = {tipomaestro.nombre}.xlsx'
	wb.save(response)
	return response
