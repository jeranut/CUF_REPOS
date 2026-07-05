# -*- coding: utf-8 -*-
# from odoo import http


# class Cuf(http.Controller):
#     @http.route('/cuf/cuf', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/cuf/cuf/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('cuf.listing', {
#             'root': '/cuf/cuf',
#             'objects': http.request.env['cuf.cuf'].search([]),
#         })

#     @http.route('/cuf/cuf/objects/<model("cuf.cuf"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('cuf.object', {
#             'object': obj
#         })

