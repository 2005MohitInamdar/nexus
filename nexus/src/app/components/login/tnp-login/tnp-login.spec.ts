import { ComponentFixture, TestBed } from '@angular/core/testing';

import { TnpLogin } from './tnp-login';

describe('TnpLogin', () => {
  let component: TnpLogin;
  let fixture: ComponentFixture<TnpLogin>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [TnpLogin]
    })
    .compileComponents();

    fixture = TestBed.createComponent(TnpLogin);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
