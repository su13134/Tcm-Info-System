# catalog/forms.py —— Django Form（不使用 models）
from django import forms
from . import constants as C, store


class HerbForm(forms.Form):
    name = forms.CharField(label='药材名称', max_length=40,
                           widget=forms.TextInput(attrs={'placeholder': '如：麻黄', 'autofocus': True}))
    alias = forms.CharField(label='别名', required=False, max_length=80)
    pinyin = forms.CharField(label='拼音 / 拉丁名', required=False, max_length=80)
    category = forms.ChoiceField(label='功效分类', choices=[(x, x) for x in C.HERB_CATEGORIES])
    nature = forms.ChoiceField(label='四气', choices=[(x, x) for x in C.FOUR_QI])
    flavors = forms.MultipleChoiceField(label='五味', choices=[(x, x) for x in C.FIVE_FLAVORS],
                                        widget=forms.CheckboxSelectMultiple)
    channels = forms.MultipleChoiceField(label='归经', choices=[(x, x) for x in C.CHANNELS],
                                         widget=forms.CheckboxSelectMultiple)
    efficacy = forms.CharField(label='功效主治', widget=forms.Textarea(attrs={'rows': 3}))
    part = forms.ChoiceField(label='药用部位', required=False,
                             choices=[('', '—')] + [(x, x) for x in C.PARTS])
    origin = forms.CharField(label='道地产区', required=False, max_length=80)
    processing = forms.CharField(label='炮制', required=False, max_length=120)
    dose_min = forms.FloatField(label='最小剂量(g)', required=False, min_value=0)
    dose_max = forms.FloatField(label='最大剂量(g)', required=False, min_value=0)
    toxicity = forms.ChoiceField(label='毒性', choices=[(x, x) for x in C.TOXICITY], initial='无毒')
    contraindication = forms.CharField(label='禁忌', required=False, widget=forms.Textarea(attrs={'rows': 2}))
    usage = forms.CharField(label='用法用量', required=False, widget=forms.Textarea(attrs={'rows': 2}))
    note = forms.CharField(label='备注', required=False, widget=forms.Textarea(attrs={'rows': 2}))

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if store.exists('herbs', 'name', name, exclude_pk=self.initial.get('id')):
            raise forms.ValidationError('该药材已存在，请勿重复录入')
        return name

    def clean(self):
        data = super().clean()
        lo, hi = data.get('dose_min'), data.get('dose_max')
        if lo is not None and hi is not None and lo > hi:
            self.add_error('dose_max', '最大剂量不能小于最小剂量')
        if not data.get('flavors'):
            self.add_error('flavors', '至少选择一味')
        if not data.get('channels'):
            self.add_error('channels', '至少选择一条归经')
        return data

    def to_record(self) -> dict:
        d = dict(self.cleaned_data)
        d['part'] = d.get('part') or ''
        return d


class FormulaForm(forms.Form):
    name = forms.CharField(label='方名', max_length=40)
    alias = forms.CharField(label='别名', required=False, max_length=80)
    source = forms.CharField(label='出处', required=False, max_length=80,
                             widget=forms.TextInput(attrs={'placeholder': '如：《伤寒论》'}))
    category = forms.ChoiceField(label='方剂分类', choices=[(x, x) for x in C.FORMULA_CATEGORIES])
    efficacy = forms.CharField(label='功用', widget=forms.Textarea(attrs={'rows': 2}))
    indication = forms.CharField(label='主治', widget=forms.Textarea(attrs={'rows': 2}))
    dosage_form = forms.ChoiceField(label='剂型', required=False,
                                    choices=[('', '—')] + [(x, x) for x in C.DOSAGE_FORMS])
    usage = forms.CharField(label='煎服法', required=False, widget=forms.Textarea(attrs={'rows': 2}))
    contraindication = forms.CharField(label='禁忌', required=False, widget=forms.Textarea(attrs={'rows': 2}))
    note = forms.CharField(label='加减化裁', required=False, widget=forms.Textarea(attrs={'rows': 2}))

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        if store.exists('formulas', 'name', name, exclude_pk=self.initial.get('id')):
            raise forms.ValidationError('该方剂已存在')
        return name

    def to_record(self) -> dict:
        d = dict(self.cleaned_data)
        d['dosage_form'] = d.get('dosage_form') or ''
        d['items'] = []
        return d


class CaseForm(forms.Form):
    patient_code = forms.CharField(label='患者编号', max_length=20,
                                   widget=forms.TextInput(attrs={'placeholder': '如：P-2026-001'}))
    gender = forms.ChoiceField(label='性别', choices=[('', '—'), ('男', '男'), ('女', '女')], required=False)
    age_range = forms.ChoiceField(label='年龄段', required=False,
                                  choices=[('', '—'), ('<20', '20 以下'), ('20-29', '20-29'),
                                           ('30-39', '30-39'), ('40-49', '40-49'),
                                           ('50-59', '50-59'), ('>60', '60 以上')])
    visit_date = forms.DateField(label='就诊日期', input_formats=['%Y-%m-%d'],
                                 widget=forms.DateInput(attrs={'type': 'date'}))
    chief_complaint = forms.CharField(label='主诉', widget=forms.Textarea(attrs={'rows': 2}))
    four_exams = forms.CharField(label='四诊记录', required=False, widget=forms.Textarea(attrs={'rows': 3}))
    syndrome = forms.ChoiceField(label='辨证（证型）', choices=[(x, x) for x in C.SYNDROMES])
    method = forms.CharField(label='治法', widget=forms.TextInput(attrs={'placeholder': '如：辛温发汗，宣肺平喘'}))
    formula_id = forms.ChoiceField(label='关联方剂', required=False,
                                   choices=[('', '— 无 / 自拟方 —')] + [])
    prescription = forms.CharField(label='处方', required=False, widget=forms.Textarea(attrs={'rows': 2}))
    outcome = forms.CharField(label='疗效/复诊', required=False, widget=forms.Textarea(attrs={'rows': 2}))
    comment = forms.CharField(label='按语', required=False, widget=forms.Textarea(attrs={'rows': 2}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        formulas = store.all_rows('formulas')
        self.fields['formula_id'].choices = [('', '— 无 / 自拟方 —')] + [
            (str(f['id']), f['name']) for f in formulas
        ]

    def clean_patient_code(self):
        v = self.cleaned_data['patient_code'].strip()
        if store.exists('cases', 'patient_code', v, exclude_pk=self.initial.get('id')):
            raise forms.ValidationError('该患者编号已存在')
        return v

    def clean_formula_id(self):
        v = self.cleaned_data.get('formula_id')
        if v in (None, ''):
            return None
        try:
            return int(v)
        except (TypeError, ValueError):
            return None

    def to_record(self) -> dict:
        d = dict(self.cleaned_data)
        d['gender'] = d.get('gender') or ''
        d['age_range'] = d.get('age_range') or ''
        return d
